"""Compute single-source-of-truth benchmark statistics into reports/stats.json.

Reads exclusively from repository data and evaluation artifacts:
- data/full_dataset/tasks.jsonl
- data/full_dataset/scenes/*.json
- data/full_dataset/build_stats.json
- data/full_dataset/rejected.jsonl
- data/real_photos/real_tasks.jsonl
- data/human_audit.csv
- reports/results.jsonl
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanket.analysis.metrics import load_dataset_and_results, wilson_interval


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def compute_stats(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Compute all dataset, verification, audit, and evaluation metrics from disk."""
    full_dir = repo_root / "data" / "full_dataset"
    tasks_path = full_dir / "tasks.jsonl"
    build_stats_path = full_dir / "build_stats.json"
    rejected_path = full_dir / "rejected.jsonl"
    real_tasks_path = repo_root / "data" / "real_photos" / "real_tasks.jsonl"
    audit_csv_path = repo_root / "data" / "human_audit.csv"
    results_path = repo_root / "reports" / "results.jsonl"

    tasks = _read_jsonl(tasks_path)
    real_tasks = _read_jsonl(real_tasks_path)
    rejections = _read_jsonl(rejected_path)
    build_stats: dict[str, Any] = (
        json.loads(build_stats_path.read_text(encoding="utf-8"))
        if build_stats_path.exists()
        else {}
    )

    n_tasks_total = len(tasks)
    pair_roles_by_id: dict[str, set[str]] = defaultdict(set)
    for t in tasks:
        pid = t.get("pair_id")
        role = t.get("pair_role")
        if pid and role:
            pair_roles_by_id[str(pid)].add(str(role))
    n_pairs = sum(1 for roles in pair_roles_by_id.values() if {"a", "b"}.issubset(roles))
    n_base = sum(1 for t in tasks if t.get("pair_role") != "b")

    counts_per_qtype: Counter[str] = Counter()
    counts_per_venue: Counter[str] = Counter()
    counts_per_template: Counter[str] = Counter()
    counts_per_script_mix: Counter[str] = Counter()
    counts_per_gold_option: Counter[str] = Counter()
    english_hidden_count = 0

    receipt_agree = 0
    receipt_fidelity = 0
    receipt_visibility = 0
    receipt_pixel = 0
    receipt_pixel_checked = 0
    receipt_blind_evaluated = 0
    vis_ratios: list[float] = []
    receipt_audit_counts: Counter[str] = Counter()

    for t in tasks:
        counts_per_qtype[str(t.get("qtype", "UNKNOWN"))] += 1
        counts_per_gold_option[str(t.get("gold", "UNKNOWN"))] += 1

        diff = t.get("difficulty") or {}
        counts_per_template[str(diff.get("template", "unknown"))] += 1

        scene_rel = t.get("scene_path", "")
        if scene_rel:
            scene_file = repo_root / scene_rel
            if scene_file.exists():
                sc = json.loads(scene_file.read_text(encoding="utf-8"))
                counts_per_venue[str(sc.get("venue_id", "unknown"))] += 1
                scripts = sc.get("knobs", {}).get("scripts") or []
                counts_per_script_mix["+".join(scripts)] += 1
                scripts_lower = {s.lower() for s in scripts}
                if "en" not in scripts_lower and "latin" not in scripts_lower:
                    english_hidden_count += 1

        rec = t.get("receipt") or {}
        if rec.get("agree"):
            receipt_agree += 1
        if rec.get("fidelity_ok"):
            receipt_fidelity += 1
        if rec.get("visibility_ok"):
            receipt_visibility += 1
        if rec.get("pixel_ok") is not None:
            receipt_pixel_checked += 1
            if rec.get("pixel_ok"):
                receipt_pixel += 1
        if rec.get("blind_correct_rate") is not None:
            receipt_blind_evaluated += 1
        if rec.get("evidence_visible_ratio") is not None:
            vis_ratios.append(float(rec["evidence_visible_ratio"]))
        receipt_audit_counts[str(rec.get("human_audit", "unaudited")).lower()] += 1

    # Blind-filter & rejection stats
    rejected_by_reason: Counter[str] = Counter()
    rejected_by_qtype: Counter[str] = Counter()
    blind_rejected_by_qtype: Counter[str] = Counter()
    for r in rejections:
        reason = str(r.get("reason", "unknown"))
        qt = str(r.get("qtype", "UNKNOWN"))
        rejected_by_reason[reason] += 1
        rejected_by_qtype[qt] += 1
        if reason == "blind_test_fail":
            blind_rejected_by_qtype[qt] += 1

    # Human audit CSV
    csv_rows = 0
    csv_pass = 0
    csv_fail = 0
    if audit_csv_path.exists():
        df_audit = pd.read_csv(audit_csv_path)
        csv_rows = len(df_audit)
        status_col = "status" if "status" in df_audit.columns else df_audit.columns[1]
        csv_pass = int((df_audit[status_col].astype(str).str.lower() == "pass").sum())
        csv_fail = csv_rows - csv_pass

    # Evaluation metrics from reports/results.jsonl
    df_res = load_dataset_and_results(results_path, tasks_path)
    eval_splits: dict[str, dict[str, dict[str, Any]]] = {"synthetic": {}, "real": {}}
    matched_synthetic_gap: dict[str, dict[str, Any]] = {}
    prompt_versions: list[str] = []
    error_rows = 0

    if not df_res.empty:
        if "prompt_version" in df_res.columns:
            prompt_versions = sorted(
                df_res["prompt_version"].dropna().astype(str).unique().tolist()
            )
        if "error" in df_res.columns:
            error_rows = int(df_res["error"].notna().sum())

        for task_set_name, sub_df in df_res.groupby("task_set"):
            split_key = "real" if str(task_set_name) == "real" else "synthetic"
            for (model_id, mode), grp in sub_df.groupby(["model_id", "mode"]):
                n_trials = len(grp)
                n_correct = int(grp["correct"].sum())
                acc = round(n_correct / n_trials, 4) if n_trials > 0 else 0.0
                w_low, w_high = wilson_interval(n_correct, n_trials)
                eval_splits[split_key].setdefault(str(model_id), {})[str(mode)] = {
                    "n": n_trials,
                    "correct": n_correct,
                    "accuracy": acc,
                    "wilson_low": w_low,
                    "wilson_high": w_high,
                }

        synth_df = df_res[df_res["task_set"] != "real"]
        for model_id, m_df in synth_df.groupby("model_id"):
            img_s = m_df[m_df["mode"] == "image"].set_index("task_id")["correct"]
            txt_s = m_df[m_df["mode"] == "text"].set_index("task_id")["correct"]
            common = img_s.index.intersection(txt_s.index)
            if len(common) > 0:
                img_acc = float(img_s.loc[common].mean())
                txt_acc = float(txt_s.loc[common].mean())
                matched_synthetic_gap[str(model_id)] = {
                    "n_matched": len(common),
                    "image_acc": round(img_acc, 4),
                    "text_acc": round(txt_acc, 4),
                    "gap_pp": round((txt_acc - img_acc) * 100.0, 2),
                }

    return {
        "dataset": {
            "n_tasks_total": n_tasks_total,
            "n_base": n_base,
            "n_pairs": n_pairs,
            "n_real_photos": len(real_tasks),
            "counts_per_qtype": dict(sorted(counts_per_qtype.items())),
            "counts_per_venue": dict(sorted(counts_per_venue.items())),
            "counts_per_template": dict(sorted(counts_per_template.items())),
            "counts_per_script_mix": dict(sorted(counts_per_script_mix.items())),
            "english_hidden_count": english_hidden_count,
            "counts_per_gold_option": dict(sorted(counts_per_gold_option.items())),
        },
        "receipts": {
            "agree": receipt_agree,
            "fidelity_ok": receipt_fidelity,
            "visibility_ok": receipt_visibility,
            "pixel_ok": receipt_pixel,
            "pixel_checked": receipt_pixel_checked,
            "blind_evaluated": receipt_blind_evaluated,
            "mean_evidence_visible_ratio": (
                round(sum(vis_ratios) / len(vis_ratios), 4) if vis_ratios else 1.0
            ),
        },
        "blind_filter": {
            "total_generated": int(build_stats.get("total_generated", 0)),
            "stage1_passed": int(build_stats.get("stage1_passed", 0)),
            "stage2_blind_passed": int(build_stats.get("stage2_blind_passed", 0)),
            "rejected_total": len(rejections),
            "rejected_by_reason": dict(sorted(rejected_by_reason.items())),
            "rejected_by_qtype": dict(sorted(rejected_by_qtype.items())),
            "blind_rejected_by_qtype": dict(sorted(blind_rejected_by_qtype.items())),
            "blind_adapter": build_stats.get("blind_adapter", "unknown"),
            "blind_threshold": build_stats.get("blind_threshold"),
            "blind_samples": build_stats.get("blind_samples"),
            "elapsed_s": build_stats.get("elapsed_s"),
            "tasks_per_min": build_stats.get("tasks_per_min"),
        },
        "human_audit": {
            "csv_rows": csv_rows,
            "csv_pass": csv_pass,
            "csv_fail": csv_fail,
            "receipt_pass": int(receipt_audit_counts.get("pass", 0)),
            "receipt_fail": int(receipt_audit_counts.get("fail", 0)),
            "receipt_unaudited": int(receipt_audit_counts.get("unaudited", 0)),
        },
        "evaluation": {
            "total_trials": len(df_res),
            "error_rows": error_rows,
            "prompt_versions": prompt_versions,
            "synthetic": eval_splits["synthetic"],
            "real": eval_splits["real"],
            "matched_synthetic_gap": matched_synthetic_gap,
        },
    }


def main() -> int:
    stats = compute_stats()
    out_path = REPO_ROOT / "reports" / "stats.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"Wrote {out_path} ({stats['dataset']['n_tasks_total']} synthetic, {stats['dataset']['n_real_photos']} real, {stats['evaluation']['total_trials']} trials)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
