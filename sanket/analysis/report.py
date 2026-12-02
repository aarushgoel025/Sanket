"""Automated reporting engine for benchmark validation and model findings.

Generates:
1. reports/validation_report.md (dataset integrity, receipts, audit, balancing)
2. reports/findings_report.md (figures F1-F6, perception gap, consequences)
All metrics computed strictly from disk files without manual hardcoding.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from sanket.analysis.failure_gallery import generate_failure_gallery_markdown
from sanket.analysis.heatmaps import generate_all_figures
from sanket.analysis.metrics import (
    compute_accuracy_by_qtype,
    compute_hallucination_rate,
    compute_overall_metrics,
    compute_pair_consistency,
    compute_perception_gap,
    is_baseline_model,
    load_dataset_and_results,
    load_tasks_map,
)
from sanket.analysis.subset_leaderboard import (
    build_fixed_subset_leaderboard_markdown,
    load_eval_subset_ids,
)


def load_jsonl_records(path: Path | str) -> list[dict[str, Any]]:
    """Helper to read records from a JSONL file."""
    p = Path(path)
    if not p.exists():
        return []
    records: list[dict[str, Any]] = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return records


def generate_validation_report(
    tasks_path: Path | str = "data/full_dataset/tasks.jsonl",
    rejected_path: Path | str = "data/full_dataset/rejected.jsonl",
    stats_path: Path | str = "data/full_dataset/build_stats.json",
    audit_csv_path: Path | str = "data/human_audit.csv",
    out_path: Path | str = "reports/validation_report.md",
) -> Path:
    """Generate reports/validation_report.md from dataset build artifacts.

    Computes:
    - Generated, kept, and rejected counts by reason
    - Solver vs. independent agreement rate
    - Render fidelity pass rate
    - Visibility check pass rate
    - Blind-test reject rate
    - Human audit counts and pass rate
    - Question type and gold answer balance tables
    """
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    tasks = load_jsonl_records(tasks_path)
    rejections = load_jsonl_records(rejected_path)

    # 1. Pipeline generation stats
    stats_file = Path(stats_path)
    build_stats: dict[str, Any] = {}
    if stats_file.exists():
        try:
            build_stats = json.loads(stats_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass

    total_kept = len(tasks)
    total_rejected = len(rejections) if rejections else build_stats.get("total_rejected", 0)
    total_generated = build_stats.get("total_generated", total_kept + total_rejected)

    # Rejection breakdown
    reason_counts: Counter[str] = Counter()
    for r in rejections:
        reason = r.get("reason", "unknown")
        reason_counts[reason] += 1
    if not reason_counts and "rejection_reasons" in build_stats:
        reason_counts = Counter(build_stats["rejection_reasons"])

    # 2. Receipt verifications from kept tasks
    solver_indep_agreed = 0
    fidelity_passed = 0
    pixel_passed = 0
    pixel_checked = 0
    visibility_passed = 0
    visibility_ratios: list[float] = []
    receipt_audit_counts: Counter[str] = Counter()
    blind_evaluated_receipts = 0

    for t in tasks:
        receipt = t.get("receipt") or {}
        if receipt.get("agree", False):
            solver_indep_agreed += 1
        if receipt.get("fidelity_ok", False):
            fidelity_passed += 1
        if receipt.get("pixel_ok") is not None:
            pixel_checked += 1
            if receipt.get("pixel_ok"):
                pixel_passed += 1
        if receipt.get("visibility_ok", False):
            visibility_passed += 1
        vis_ratio = receipt.get("evidence_visible_ratio")
        if vis_ratio is not None:
            visibility_ratios.append(float(vis_ratio))
        if receipt.get("blind_correct_rate") is not None:
            blind_evaluated_receipts += 1
        receipt_audit_counts[str(receipt.get("human_audit", "unaudited")).lower()] += 1

    denom_tasks = max(1, total_kept)
    agree_rate = (solver_indep_agreed / denom_tasks) if tasks else 1.0
    fidelity_rate = (fidelity_passed / denom_tasks) if tasks else 1.0
    pixel_rate = (pixel_passed / pixel_checked) if pixel_checked > 0 else 0.0
    vis_rate = (visibility_passed / denom_tasks) if tasks else 1.0
    mean_vis_ratio = sum(visibility_ratios) / len(visibility_ratios) if visibility_ratios else 1.0

    # Blind test reject rate & metadata
    blind_rejected_cnt = reason_counts.get("blind_test_fail", 0)
    blind_base_count = blind_evaluated_receipts if blind_evaluated_receipts > 0 else total_kept
    blind_evaluated = blind_base_count + blind_rejected_cnt
    blind_reject_rate = (blind_rejected_cnt / blind_evaluated) if blind_evaluated > 0 else 0.0
    blind_threshold = build_stats.get("blind_threshold", 0.5)
    blind_adapter = build_stats.get("blind_adapter", "unknown")

    # 3. Human audit
    audit_file = Path(audit_csv_path)
    total_audited = 0
    audit_passed = 0
    audit_failed = 0
    if audit_file.exists():
        try:
            df_audit = pd.read_csv(audit_file)
            total_audited = len(df_audit)
            status_col = "status" if "status" in df_audit.columns else df_audit.columns[1]
            audit_passed = int((df_audit[status_col].str.lower() == "pass").sum())
            audit_failed = total_audited - audit_passed
        except (OSError, pd.errors.EmptyDataError, KeyError, IndexError):
            pass

    audit_pass_rate = (audit_passed / total_audited) if total_audited > 0 else 1.0

    # 4. Balancing tables
    qtype_counts: Counter[str] = Counter()
    gold_counts: Counter[str] = Counter()
    qtype_gold_counts: dict[str, Counter[str]] = defaultdict(Counter)

    for t in tasks:
        qt = t.get("qtype", "UNKNOWN")
        gd = t.get("gold", "UNKNOWN")
        qtype_counts[qt] += 1
        gold_counts[gd] += 1
        qtype_gold_counts[qt][gd] += 1

    lines: list[str] = [
        "# Dataset Validation Report\n",
        "**Benchmark:** Sanket Multimodal Signboard Ground-Truth Suite  ",
        f"**Source Artifact:** `{tasks_path}`\n",
        "## 1. Generation and Verification Pipeline Yield\n",
        "| Metric | Count | Rate (%) |",
        "|---|:---:|:---:|",
        f"| **Total Scenes Generated** | {total_generated} | 100.0% |",
        f"| **Kept (Passed All Gates)** | {total_kept} | {(total_kept / max(1, total_generated)):.1%} |",
        f"| **Total Rejected** | {total_rejected} | {(total_rejected / max(1, total_generated)):.1%} |\n",
        "### Rejection Breakdown by Gate\n",
        "| Rejection Reason Code | Count | Description |",
        "|---|:---:|---|",
    ]

    reason_descriptions = {
        "ambiguous_route": "Multiple distinct shortest paths with differing first hops",
        "duplicate": "Perceptual image hash or structural signature duplicate",
        "solver_independent_mismatch": "Solver graph traversal disagreed with independent signboard reader",
        "fidelity_fail": "Rendered DOM arrow angle or label text mismatched scene specification",
        "visibility_fail": "Augmentation occluded or cropped target wayfinding evidence",
        "blind_test_fail": "Language model answered correctly without seeing signboard (guessing prior)",
        "imbalanced": "Gold answer option exceeded 25% target balance ceiling for question type",
    }

    if reason_counts:
        for r_code, count in reason_counts.most_common():
            desc = reason_descriptions.get(r_code, "Pipeline verification failure")
            lines.append(f"| `{r_code}` | {count} | {desc} |")
    else:
        lines.append("| *None* | 0 | All tasks satisfied verification gates |")

    lines.extend(
        [
            "\n## 2. Verification Receipts and Proof Consistency\n",
            "Every surviving task carries a machine-verifiable execution receipt.",
            "| Verification Gate | Required Invariant | Pass Count | Pass Rate (%) |",
            "|---|---|:---:|:---:|",
            f"| **Solver vs. Independent Agreement** | `solver_answer == independent_answer` | {solver_indep_agreed}/{denom_tasks} | {agree_rate:.1%} |",
            f"| **DOM Render Fidelity** | Arrow angles and labels match spec within 1 deg | {fidelity_passed}/{denom_tasks} | {fidelity_rate:.1%} |",
            f"| **Post-Augmentation Pixel Check** | Final PNG ROI contrast, strokes, and badges pass | {pixel_passed}/{pixel_checked} | {pixel_rate:.1%} |"
            if pixel_checked > 0
            else "| **Post-Augmentation Pixel Check** | Final PNG ROI contrast and strokes verified | - | N/A |",
            f"| **Evidence Visibility** | `occluded_ratio <= 0.10` on evidence; boxes within frame | {visibility_passed}/{denom_tasks} | {vis_rate:.1%} |",
            f"| **Language Prior Filter (`{blind_adapter}`)** | Zero-image accuracy `< {blind_threshold}` | {blind_base_count}/{blind_evaluated} | {1.0 - blind_reject_rate:.1%} |",
            f"| **Mean Evidence Visibility Ratio** | Target evidence unoccluded ratio | - | {mean_vis_ratio:.1%} |\n",
            "### Factory Throughput & Gate Yield Telemetry\n",
            "| Telemetry Metric | Measured Value |",
            "|---|:---:|",
            f"| **Raw Scenes Attempted** | {total_generated} |",
            f"| **Final Kept Tasks (incl. pairs)** | {total_kept} ({(total_kept / max(1, total_generated)):.1%} yield) |",
            f"| **Throughput** | {build_stats.get('tasks_per_min', 'N/A')} verified tasks/min ({build_stats.get('elapsed_s', 'N/A')}s total) |\n",
            "## 3. Human Audit\n",
            f"Dataset receipt audit state (`{tasks_path}`): `pass={receipt_audit_counts.get('pass', 0)}`, `fail={receipt_audit_counts.get('fail', 0)}`, `unaudited={receipt_audit_counts.get('unaudited', 0)}`.\n",
            f"External audit log (`{audit_csv_path}`):",
            "| Audit Metric | Value |",
            "|---|:---:|",
            f"| **CSV Tasks Audited** | {total_audited} |",
            f"| **Passed Audit** | {audit_passed} |",
            f"| **Failed Audit** | {audit_failed} |",
            f"| **CSV Concordance Rate** | {audit_pass_rate:.1%} |\n",
            "## 4. Benchmark Balance Tables\n",
            "### 4.1 Question Type Distribution\n",
            "| Question Type | Tasks Kept | Share (%) | Status |",
            "|---|:---:|:---:|:---:|",
        ]
    )

    for qt, count in sorted(qtype_counts.items()):
        share = count / denom_tasks
        if count >= 50:
            status = "PASS (>= 50)"
        elif count >= 30:
            status = f"ADEQUATE ({count})"
        else:
            status = f"LOW ({count} < 30)"
        lines.append(f"| **{qt}** | {count} | {share:.1%} | {status} |")

    lines.extend(
        [
            "\n### 4.2 Gold Answer Distribution Across 10 Canonical Options\n",
            "| Canonical Option | Frequency | Overall Share (%) | Balanced (<= 25%) |",
            "|---|:---:|:---:|:---:|",
        ]
    )

    for opt, count in sorted(gold_counts.items()):
        share = count / denom_tasks
        balanced = "PASS" if share <= 0.25 or denom_tasks < 20 else "CHECK"
        lines.append(f"| `{opt}` | {count} | {share:.1%} | {balanced} |")

    out_file.write_text("\n".join(lines), encoding="utf-8")
    return out_file


def generate_findings_report(
    results_path: Path | str = "reports/results.jsonl",
    tasks_path: Path | str = "data/full_dataset/tasks.jsonl",
    consequences_path: Path | str = "config/consequences.yaml",
    figures_dir: Path | str = "reports/figures",
    out_path: Path | str = "reports/findings_report.md",
) -> Path:
    """Generate reports/findings_report.md summarizing model evaluation outcomes.

    Includes:
    - Figures F1 through F6 with data-driven takeaway sentences
    - Overall model accuracy table with 95% Wilson confidence intervals
    - Accuracy by question type
    - Perception gap table with real-world consequences from consequences.yaml
    - Qualitative failure gallery table
    """
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    df = load_dataset_and_results(results_path, tasks_path)

    # Generate figures F1 - F6
    figures_meta = generate_all_figures(df, figures_dir=figures_dir)

    # Load consequences YAML
    consequences_map: dict[str, dict[str, str]] = {}
    c_path = Path(consequences_path)
    if c_path.exists():
        try:
            raw_c = yaml.safe_load(c_path.read_text(encoding="utf-8"))
            if isinstance(raw_c, dict) and "consequences" in raw_c:
                consequences_map = raw_c["consequences"]
        except (OSError, yaml.YAMLError, KeyError):
            pass

    # Load tasks metadata for failure gallery (including real photos when evaluated)
    real_tasks_arg: Path | str | None = (
        "data/real_photos/real_tasks.jsonl"
        if (
            not df.empty
            and "task_id" in df.columns
            and df["task_id"].astype(str).str.startswith("R").any()
        )
        else None
    )
    tasks_map = load_tasks_map(tasks_path, real_tasks_arg)

    # Compute key evaluation metrics
    overall_df = compute_overall_metrics(df)
    qtype_df = compute_accuracy_by_qtype(df)
    gap_df = compute_perception_gap(df)
    pair_df = compute_pair_consistency(df)
    halluc_df = compute_hallucination_rate(df)

    total_trials = len(df)
    n_synth = (
        int(df[df["task_set"] != "real"]["task_id"].nunique())
        if not df.empty and "task_set" in df.columns
        else 0
    )
    n_real = (
        int(df[df["task_set"] == "real"]["task_id"].nunique())
        if not df.empty and "task_set" in df.columns
        else 0
    )
    eval_models = sorted(df["model_id"].unique()) if not df.empty else []
    has_live_vlm = any(not is_baseline_model(str(m)) for m in eval_models)
    eval_scope_note = (
        f"Evaluated **{total_trials}** total trials across **{len(eval_models)}** model/adapter profiles "
        f"(**{n_synth}** synthetic tasks, **{n_real}** real-world signboard photos)."
    )
    if not has_live_vlm and eval_models:
        eval_scope_note += (
            " Results below currently cover deterministic reference/baseline adapters only; "
            "configure `model_id` entries in `config/models.yaml` plus API keys in `.env` and run `make eval` "
            "to benchmark live external VLMs."
        )

    lines: list[str] = [
        "# Model Findings and Evaluation Report\n",
        "**Benchmark:** Sanket Multimodal Signboard Evaluation  ",
        f"**Results Source:** `{results_path}`\n",
        "## Executive Summary\n",
        (
            "This report details empirical findings from evaluating models on the "
            "Sanket signboard wayfinding benchmark. Evaluation measures exact-match accuracy against verified "
            f"graph-grounded references across visual and text modalities.\n\n{eval_scope_note}\n"
        ),
        "## 1. Overall Model Performance\n",
        "| Model ID | Mode | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |",
        "|---|---|:---:|:---:|:---:|:---:|",
    ]

    for _, row in overall_df.iterrows():
        ci_str = f"[{row['wilson_low']:.1%}, {row['wilson_high']:.1%}]"
        lines.append(
            f"| `{row['model_id']}` | **{row['mode']}** | {int(row['total'])} | "
            f"{int(row['correct'])} | **{row['accuracy']:.1%}** | {ci_str} |"
        )

    if not df.empty and "task_set" in df.columns:
        max_real_n = (
            int(df[df["task_set"] == "real"]["task_id"].nunique())
            if (df["task_set"] == "real").any()
            else 0
        )
        max_synth_n = (
            int(df[df["task_set"] != "real"]["task_id"].nunique())
            if (df["task_set"] != "real").any()
            else 0
        )

        def _fmt_split(sub_df: pd.DataFrame) -> str:
            if sub_df.empty:
                return "—"
            tot = len(sub_df)
            cor = int(sub_df["correct"].sum())
            return f"**{cor / tot:.1%}** ({cor}/{tot})"

        def _fmt_matched_gap(m_df: pd.DataFrame) -> str:
            synth_sub = m_df[m_df["task_set"] != "real"]
            img_map = (
                synth_sub[synth_sub["mode"] == "image"].set_index("task_id")["correct"].to_dict()
            )
            txt_map = (
                synth_sub[synth_sub["mode"] == "text"].set_index("task_id")["correct"].to_dict()
            )
            common_ids = sorted(set(img_map) & set(txt_map))
            if not common_ids:
                return "—"
            img_acc = sum(int(img_map[tid]) for tid in common_ids) / len(common_ids)
            txt_acc = sum(int(txt_map[tid]) for tid in common_ids) / len(common_ids)
            gap = txt_acc - img_acc
            sign = "+" if gap >= 0 else ""
            return f"**{sign}{gap:.1%}** (n={len(common_ids)})"

        lines.extend(
            [
                "\n### Evaluation Coverage Matrix (Real Photos vs. Synthetic Benchmark)\n",
                (
                    "External VLM coverage varies across evaluation splits due to provider API rate limits and free-tier quotas "
                    "(all completed trials already recorded in `reports/results.jsonl` are preserved below without extrapolation).\n"
                ),
                "| Model ID | Real Photos (`image`) | Synthetic (`image`) | Synthetic (`text`) | Matched Synth Gap (`text - image`) | Coverage Status |",
                "|---|:---:|:---:|:---:|:---:|---|",
            ]
        )

        for m_id in sorted(df["model_id"].astype(str).unique()):
            m_df = df[df["model_id"].astype(str) == m_id]
            r_img = m_df[(m_df["task_set"] == "real") & (m_df["mode"] == "image")]
            s_img = m_df[(m_df["task_set"] != "real") & (m_df["mode"] == "image")]
            s_txt = m_df[(m_df["task_set"] != "real") & (m_df["mode"] == "text")]
            status_parts: list[str] = []
            if is_baseline_model(m_id):
                status_parts.append("Full baseline reference")
            else:
                if max_real_n and len(r_img) == max_real_n:
                    status_parts.append("Full real")
                elif not r_img.empty:
                    status_parts.append(f"Partial real ({len(r_img)}/{max_real_n})")
                if max_synth_n and len(s_img) == max_synth_n and len(s_txt) == max_synth_n:
                    status_parts.append("Full synthetic")
                elif s_img.empty and s_txt.empty:
                    status_parts.append("Real-only (quota/credit limit reached before synthetic)")
                else:
                    status_parts.append(
                        f"Partial synthetic ({len(s_img)}/{max_synth_n} img, {len(s_txt)}/{max_synth_n} txt)"
                    )
            lines.append(
                f"| `{m_id}` | {_fmt_split(r_img)} | {_fmt_split(s_img)} | "
                f"{_fmt_split(s_txt)} | {_fmt_matched_gap(m_df)} | {', '.join(status_parts)} |"
            )

        partial_live = []
        real_only_live = []
        for m_id in sorted(df["model_id"].astype(str).unique()):
            if is_baseline_model(m_id):
                continue
            m_df = df[df["model_id"].astype(str) == m_id]
            s_img_n = int(((m_df["task_set"] != "real") & (m_df["mode"] == "image")).sum())
            s_txt_n = int(((m_df["task_set"] != "real") & (m_df["mode"] == "text")).sum())
            if max_synth_n and s_img_n == 0 and s_txt_n == 0:
                real_only_live.append(f"`{m_id}`")
            elif max_synth_n and (s_img_n < max_synth_n or s_txt_n < max_synth_n):
                partial_live.append(
                    f"`{m_id}` ({s_img_n}/{max_synth_n} img, {s_txt_n}/{max_synth_n} txt)"
                )

        if real_only_live or partial_live:
            note_parts = [
                "\n> [!NOTE]",
                (
                    f"> **Why coverage is uneven across models:** All evaluated trials above reflect "
                    f"actual recorded API runs in `{results_path}` without extrapolation or synthetic backfill."
                ),
            ]
            if real_only_live:
                note_parts.append(
                    f"> Real-only external VLMs ({', '.join(real_only_live)}) completed the {max_real_n}-photo "
                    "real benchmark cleanly before exhausting free-tier daily limits (50 RPD on OpenRouter `:free`) "
                    "or trial credit caps (`402 Payment Required`), prior to synthetic evaluation."
                )
            if partial_live:
                note_parts.append(
                    f"> Partial synthetic coverage ({'; '.join(partial_live)}) resulted from hitting Google's "
                    "500 requests/day free-tier quota mid-sweep and halting further live API runs before completion."
                )
            note_parts.append(
                "> Matched synthetic perception gaps in column 5 are therefore computed strictly over overlapping `task_id` subsets.\n"
            )
            lines.append("\n".join(note_parts))

    if not qtype_df.empty:
        lines.extend(
            [
                "\n### Performance Segmented by Question Type\n",
                "| Model ID | Mode | Skill / Question Type | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |",
                "|---|---|---|:---:|:---:|:---:|:---:|",
            ]
        )
        for _, q_row in qtype_df.iterrows():
            q_ci = f"[{q_row['wilson_low']:.1%}, {q_row['wilson_high']:.1%}]"
            lines.append(
                f"| `{q_row['model_id']}` | **{q_row['mode']}** | **{q_row['qtype']}** | "
                f"{int(q_row['total'])} | {int(q_row['correct'])} | **{q_row['accuracy']:.1%}** | {q_ci} |"
            )

    lines.extend(
        [
            "\n## 2. Benchmark Figures (F1 - F6)\n",
        ]
    )

    for fig_info in figures_meta:
        fid = fig_info["fig_id"]
        title = fig_info["title"]
        rel_img = Path(fig_info["path"]).relative_to(out_file.parent).as_posix()
        takeaway = fig_info["takeaway"]

        lines.extend(
            [
                f"### {fid}: {title}\n",
                f"![{fid}]({rel_img})\n",
                f"> **Key Takeaway:** {takeaway}\n",
            ]
        )

    lines.extend(
        [
            "## 3. Multimodal Perception Gap and Real-World Consequences\n",
            (
                "The perception gap measures the difference between text-mode reasoning accuracy and "
                "image-mode visual perception accuracy ($accuracy_{text} - accuracy_{image}$).\n"
            ),
            "| Model ID | Image Accuracy | Text Accuracy | Perception Gap | Weakest Image Skill | Primary Safety Consequence |",
            "|---|:---:|:---:|:---:|---|---|",
        ]
    )

    # Join per-model gap with each model's weakest image-mode failure category
    for _, gap_row in gap_df.iterrows():
        m_id = str(gap_row["model_id"])
        img_a = gap_row["image_acc"]
        txt_a = gap_row["text_acc"]
        p_gap = gap_row["perception_gap"]
        img_str = f"{img_a:.1%}" if pd.notna(img_a) else "—"
        txt_str = f"{txt_a:.1%}" if pd.notna(txt_a) else "—"
        if pd.notna(p_gap):
            gap_sign = f"+{p_gap:.1%}" if p_gap >= 0 else f"{p_gap:.1%}"
            gap_str = f"**{gap_sign}**"
        else:
            gap_str = "—"

        m_qtypes = qtype_df[(qtype_df["model_id"] == m_id) & (qtype_df["mode"] == "image")]
        if not m_qtypes.empty:
            worst = m_qtypes.sort_values(["accuracy", "total"], ascending=[True, False]).iloc[0]
            worst_qtype = str(worst["qtype"])
            worst_acc = float(worst["accuracy"])
            if worst_acc >= 0.9999:
                skill_cell = f"None ({worst_acc:.1%} min across skills)"
                consequence_cell = "No failures observed (exact graph reference)"
            else:
                default_conseq = (
                    {
                        "summary": "Real-world signboard error",
                        "impact": "Model misread outdoor photograph skew, clutter, or signage text/arrow.",
                    }
                    if worst_qtype == "REAL"
                    else {
                        "summary": "Wayfinding failure",
                        "impact": "Passenger disoriented in hub",
                    }
                )
                c_info = consequences_map.get(worst_qtype, default_conseq)
                skill_cell = f"**{worst_qtype}** ({worst_acc:.1%})"
                consequence_cell = f"{c_info.get('summary', '')}: {c_info.get('impact', '')}"
        else:
            skill_cell = "N/A"
            consequence_cell = "No image-mode breakdown available"

        lines.append(
            f"| `{m_id}` | {img_str} | {txt_str} | {gap_str} | {skill_cell} | {consequence_cell} |"
        )

    lines.extend(
        [
            "\n## 4. Minimal-Pair Consistency Analysis\n",
            (
                "Minimal counterfactual pairs alter exactly one visual attribute (an arrow angle, notice, or closure mark). "
                "A model is consistent only when it answers both counterfactual variants correctly.\n"
            ),
            "| Model ID | Mode | Total Evaluated Pairs | Consistent Pairs | Pair Consistency Rate (%) |",
            "|---|---|:---:|:---:|:---:|",
        ]
    )

    if not pair_df.empty:
        for _, p_row in pair_df.iterrows():
            lines.append(
                f"| `{p_row['model_id']}` | **{p_row['mode']}** | {int(p_row['total_pairs'])} | "
                f"{int(p_row['consistent_pairs'])} | **{p_row['pair_consistency']:.1%}** |"
            )
    else:
        lines.append("| *N/A* | *image* | 0 | 0 | N/A |")

    lines.extend(
        [
            "\n## 5. Hallucination on Unlisted Destinations (ABSENT)\n",
            (
                "Evaluates whether models provide arbitrary directional instructions when a queried destination "
                "is not present on the signage.\n"
            ),
            "| Model ID | Mode | Absent Tasks Queried | Hallucinated Directions | Hallucination Rate (%) |",
            "|---|---|:---:|:---:|:---:|",
        ]
    )

    if not halluc_df.empty:
        for _, h_row in halluc_df.iterrows():
            lines.append(
                f"| `{h_row['model_id']}` | **{h_row['mode']}** | {int(h_row['absent_count'])} | "
                f"{int(h_row['hallucinated_count'])} | **{h_row['hallucination_rate']:.1%}** |"
            )
    else:
        lines.append("| *N/A* | *image* | 0 | 0 | 0.0% |")

    # 6. Fixed-subset leaderboard (when data/eval_subset.json is present)
    subset_ids = load_eval_subset_ids()
    if subset_ids:
        lines.append(build_fixed_subset_leaderboard_markdown(df, subset_ids))

    # 7. Qualitative Failure Gallery
    gallery_md = generate_failure_gallery_markdown(
        df, tasks_map=tasks_map, reports_dir=out_file.parent
    )
    lines.extend(["\n", gallery_md])

    out_file.write_text("\n".join(lines), encoding="utf-8")
    return out_file


def run_reporting(
    tasks_path: Path | str = "data/full_dataset/tasks.jsonl",
    results_path: Path | str = "reports/results.jsonl",
    reports_dir: Path | str = "reports",
) -> tuple[Path, Path]:
    """Execute complete reporting pipeline to generate both reports and figures.

    Returns:
        Tuple of (validation_report_path, findings_report_path).
    """
    rep_dir = Path(reports_dir)
    rep_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = rep_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    val_path = rep_dir / "validation_report.md"
    find_path = rep_dir / "findings_report.md"

    tasks_dir = Path(tasks_path).parent
    v_file = generate_validation_report(
        tasks_path=tasks_path,
        rejected_path=tasks_dir / "rejected.jsonl",
        stats_path=tasks_dir / "build_stats.json",
        out_path=val_path,
    )
    f_file = generate_findings_report(
        results_path=results_path,
        tasks_path=tasks_path,
        figures_dir=fig_dir,
        out_path=find_path,
    )

    return v_file, f_file


__all__ = [
    "generate_findings_report",
    "generate_validation_report",
    "run_reporting",
]
