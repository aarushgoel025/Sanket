"""Fixed-subset leaderboard builder for reports/findings_report.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from sanket.analysis.metrics import wilson_interval


def build_fixed_subset_leaderboard_markdown(
    df: pd.DataFrame,
    subset_ids: list[str],
) -> str:
    """Render the Fixed-subset leaderboard section from evaluation results.

    Computes:
    - Per-model image accuracy, 95% Wilson CI, n (flagged 'partial' if n < len(subset_ids))
    - Text-mode accuracy and perception gap strictly on matched image+text tasks
    - Per-model x qtype accuracy table on the fixed subset (image mode)
    """
    if not subset_ids:
        return ""

    subset_set = {str(x) for x in subset_ids}
    target_n = len(subset_set)
    lines: list[str] = [
        f"\n## Fixed-subset leaderboard ({target_n} tasks)\n",
        (
            "Evaluates all recorded models on the identical stratified fixed subset "
            "(`data/eval_subset.json`). Text-mode accuracy and perception gap are computed "
            "strictly over tasks with both `image` and `text` results.\n"
        ),
    ]

    if df.empty or "task_id" not in df.columns:
        lines.append("*No evaluation results recorded for the fixed subset.*\n")
        return "\n".join(lines)

    sub = df[df["task_id"].astype(str).isin(subset_set)].copy()
    if sub.empty:
        lines.append("*No evaluation results match `data/eval_subset.json` yet.*\n")
        return "\n".join(lines)

    lines.extend(
        [
            "| Model ID | Image n | Image Accuracy | 95% Wilson CI | Matched Text n | Text Acc (Matched) | Perception Gap (text - image) | Status |",
            "|---|:---:|:---:|:---:|:---:|:---:|:---:|---|",
        ]
    )

    models = sorted(sub["model_id"].astype(str).unique())
    for m_id in models:
        m_df = sub[sub["model_id"].astype(str) == m_id]
        img_df = m_df[m_df["mode"] == "image"].drop_duplicates(subset=["task_id"])
        txt_df = m_df[m_df["mode"] == "text"].drop_duplicates(subset=["task_id"])

        img_n = len(img_df)
        if img_n > 0:
            img_cor = int(img_df["correct"].sum())
            img_acc = img_cor / img_n
            w_lo, w_hi = wilson_interval(img_cor, img_n)
            img_acc_str = f"**{img_acc:.1%}** ({img_cor}/{img_n})"
            ci_str = f"[{w_lo:.1%}, {w_hi:.1%}]"
        else:
            img_acc_str = "—"
            ci_str = "—"

        img_map = img_df.set_index("task_id")["correct"].to_dict() if not img_df.empty else {}
        txt_map = txt_df.set_index("task_id")["correct"].to_dict() if not txt_df.empty else {}
        matched_ids = sorted(set(img_map) & set(txt_map))
        matched_n = len(matched_ids)
        if matched_n > 0:
            m_img_acc = sum(int(img_map[tid]) for tid in matched_ids) / matched_n
            m_txt_acc = sum(int(txt_map[tid]) for tid in matched_ids) / matched_n
            gap = m_txt_acc - m_img_acc
            txt_str = f"**{m_txt_acc:.1%}**"
            gap_str = f"**{gap:+.1%}**"
        else:
            txt_str = "—"
            gap_str = "—"

        status = "complete" if img_n >= target_n else f"partial (n={img_n}/{target_n})"
        lines.append(
            f"| `{m_id}` | {img_n} | {img_acc_str} | {ci_str} | {matched_n} | {txt_str} | {gap_str} | {status} |"
        )

    # Per model x qtype breakdown on fixed subset (image mode)
    img_all = sub[sub["mode"] == "image"].drop_duplicates(subset=["model_id", "task_id"])
    if not img_all.empty and "qtype" in img_all.columns:
        lines.extend(
            [
                "\n### Fixed-Subset Per-Skill Breakdown (Image Mode)\n",
                "| Model ID | Question Type | n | Correct | Accuracy | 95% Wilson CI | Status |",
                "|---|---|:---:|:---:|:---:|:---:|---|",
            ]
        )
        for (m_id, qt), grp in img_all.groupby(["model_id", "qtype"]):
            n_q = len(grp)
            c_q = int(grp["correct"].sum())
            acc_q = c_q / n_q if n_q > 0 else 0.0
            lo_q, hi_q = wilson_interval(c_q, n_q)
            q_status = "complete" if n_q >= 14 else f"partial (n={n_q})"
            lines.append(
                f"| `{m_id}` | **{qt}** | {n_q} | {c_q} | **{acc_q:.1%}** | [{lo_q:.1%}, {hi_q:.1%}] | {q_status} |"
            )

    return "\n".join(lines) + "\n"


def load_eval_subset_ids(subset_path: Path | str = "data/eval_subset.json") -> list[str]:
    p = Path(subset_path)
    if not p.exists():
        return []
    data: list[Any] = json.loads(p.read_text(encoding="utf-8"))
    return [str(x) for x in data]


__all__ = ["build_fixed_subset_leaderboard_markdown", "load_eval_subset_ids"]
