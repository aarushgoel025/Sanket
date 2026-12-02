"""Tests for fixed evaluation subset determinism, balance, CLI --subset, and leaderboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from sanket.analysis.subset_leaderboard import build_fixed_subset_leaderboard_markdown
from scripts.make_eval_subset import build_eval_subset


def test_eval_subset_deterministic_and_balanced() -> None:
    """build_eval_subset must be deterministic, balanced (+/-1), and include >=10 complete pairs."""
    tasks_path = Path("data/full_dataset/tasks.jsonl")
    results_path = Path("reports/results.jsonl")

    ids_1, meta_1 = build_eval_subset(
        tasks_path, results_path, per_qtype=14, min_pairs=10, seed=2026
    )
    ids_2, meta_2 = build_eval_subset(
        tasks_path, results_path, per_qtype=14, min_pairs=10, seed=2026
    )

    assert ids_1 == ids_2
    assert meta_1 == meta_2
    assert meta_1["total"] == 98
    assert meta_1["complete_pairs"] >= 10

    counts = list(meta_1["per_qtype"].values())
    assert max(counts) - min(counts) <= 1
    assert all(c == 14 for c in counts)


def test_fixed_subset_leaderboard_handles_partial_models() -> None:
    """Leaderboard builder handles partial models, missing text mode, and matched perception gap."""
    subset_ids = ["t1", "t2", "t3", "t4"]
    rows = [
        # full_model: 4/4 image, 2/4 text (matched n=2)
        {
            "task_id": "t1",
            "model_id": "full_model",
            "mode": "image",
            "correct": True,
            "qtype": "DIRECT",
        },
        {
            "task_id": "t2",
            "model_id": "full_model",
            "mode": "image",
            "correct": False,
            "qtype": "DIRECT",
        },
        {
            "task_id": "t3",
            "model_id": "full_model",
            "mode": "image",
            "correct": True,
            "qtype": "CLOSURE",
        },
        {
            "task_id": "t4",
            "model_id": "full_model",
            "mode": "image",
            "correct": True,
            "qtype": "ABSENT",
        },
        {
            "task_id": "t1",
            "model_id": "full_model",
            "mode": "text",
            "correct": True,
            "qtype": "DIRECT",
        },
        {
            "task_id": "t2",
            "model_id": "full_model",
            "mode": "text",
            "correct": True,
            "qtype": "DIRECT",
        },
        # partial_model: only 2/4 image, 0 text
        {
            "task_id": "t1",
            "model_id": "partial_model",
            "mode": "image",
            "correct": True,
            "qtype": "DIRECT",
        },
        {
            "task_id": "t3",
            "model_id": "partial_model",
            "mode": "image",
            "correct": False,
            "qtype": "CLOSURE",
        },
    ]
    df = pd.DataFrame(rows)
    md = build_fixed_subset_leaderboard_markdown(df, subset_ids)

    assert "## Fixed-subset leaderboard (4 tasks)" in md
    assert "`full_model`" in md and "complete" in md
    assert "`partial_model`" in md and "partial (n=2/4)" in md
    assert "+50.0%" in md  # matched n=2: image 1/2 (50%) vs text 2/2 (100%)
