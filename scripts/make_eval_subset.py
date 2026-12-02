"""Build a deterministic stratified fixed evaluation subset -> data/eval_subset.json.

Samples ~98 tasks (14 per qtype across all 7 qtypes, seed=2026), including at
least 10 complete counterfactual minimal pairs (both 'a' and 'b' roles).
Prioritizes tasks that already have both image and text results for
gemini-2.5-flash (prompt_version='v2') to maximize zero-API-cost matched pairs.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent


def _gemini_both_mode_ids(results_path: Path, model_id: str = "gemini-2.5-flash") -> set[str]:
    if not results_path.exists():
        return set()
    modes_by_tid: dict[str, set[str]] = defaultdict(set)
    for line in results_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if (
            r.get("model_id") == model_id
            and r.get("prompt_version") == "v2"
            and r.get("task_set") != "real"
        ):
            modes_by_tid[str(r["task_id"])].add(str(r.get("mode", "")))
    return {tid for tid, modes in modes_by_tid.items() if {"image", "text"}.issubset(modes)}


def build_eval_subset(
    tasks_path: Path,
    results_path: Path,
    per_qtype: int = 14,
    min_pairs: int = 10,
    seed: int = 2026,
) -> tuple[list[str], dict[str, Any]]:
    """Deterministically construct a stratified evaluation subset of task_ids."""
    tasks: list[dict[str, Any]] = [
        json.loads(line)
        for line in tasks_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    both_ids = _gemini_both_mode_ids(results_path)

    # Check if every qtype has >= per_qtype tasks with both image and text gemini-2.5-flash results
    both_by_qt: dict[str, list[dict[str, Any]]] = defaultdict(list)
    all_by_qt: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in tasks:
        qt = str(t.get("qtype", "UNKNOWN"))
        all_by_qt[qt].append(t)
        if str(t["task_id"]) in both_ids:
            both_by_qt[qt].append(t)

    all_qtypes = sorted(all_by_qt.keys())
    all_have_enough_both = all(len(both_by_qt[qt]) >= per_qtype for qt in all_qtypes)

    # Group complete minimal pairs by qtype
    pairs_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in tasks:
        pid = t.get("pair_id")
        if pid:
            pairs_by_id[str(pid)].append(t)

    complete_pairs_by_qt: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for pid, grp in sorted(pairs_by_id.items()):
        if len(grp) == 2:
            grp_sorted = sorted(grp, key=lambda x: 0 if x.get("pair_role") == "a" else 1)
            qt = str(grp_sorted[0].get("qtype", "UNKNOWN"))
            complete_pairs_by_qt[qt].append((grp_sorted[0], grp_sorted[1]))

    rng = np.random.default_rng(seed)
    selected_ids: list[str] = []
    selected_set: set[str] = set()
    pairs_included = 0

    # First allocate complete pairs across qtypes that have them (up to min_pairs + buffer)
    pair_qtypes = [qt for qt in all_qtypes if complete_pairs_by_qt[qt]]
    pairs_per_qt = max(2, (min_pairs + len(pair_qtypes) - 1) // max(1, len(pair_qtypes)))

    for qt in all_qtypes:
        qt_selected: list[str] = []

        # 1. Include complete pairs for this qtype, prioritizing pairs where both are in both_ids
        if complete_pairs_by_qt[qt]:
            pair_pool = list(complete_pairs_by_qt[qt])
            rng.shuffle(pair_pool)
            pair_pool.sort(
                key=lambda ab: (
                    0
                    if (str(ab[0]["task_id"]) in both_ids and str(ab[1]["task_id"]) in both_ids)
                    else 1
                )
            )
            for a_t, b_t in pair_pool[:pairs_per_qt]:
                if len(qt_selected) + 2 <= per_qtype:
                    a_id, b_id = str(a_t["task_id"]), str(b_t["task_id"])
                    qt_selected.extend([a_id, b_id])
                    selected_set.update([a_id, b_id])
                    pairs_included += 1

        # 2. Fill remaining slots up to per_qtype, prioritizing tasks in both_ids
        remaining_needed = per_qtype - len(qt_selected)
        if remaining_needed > 0:
            pool_both = sorted(
                [t for t in both_by_qt[qt] if str(t["task_id"]) not in selected_set],
                key=lambda x: str(x["task_id"]),
            )
            pool_other = sorted(
                [
                    t
                    for t in all_by_qt[qt]
                    if str(t["task_id"]) not in selected_set and str(t["task_id"]) not in both_ids
                ],
                key=lambda x: str(x["task_id"]),
            )

            rng.shuffle(pool_both)
            take_both = pool_both[:remaining_needed]
            for t in take_both:
                tid = str(t["task_id"])
                qt_selected.append(tid)
                selected_set.add(tid)

            still_needed = per_qtype - len(qt_selected)
            if still_needed > 0 and not all_have_enough_both:
                rng.shuffle(pool_other)
                for t in pool_other[:still_needed]:
                    tid = str(t["task_id"])
                    qt_selected.append(tid)
                    selected_set.add(tid)

        selected_ids.extend(qt_selected)

    selected_ids.sort()
    qt_map = {str(t["task_id"]): str(t["qtype"]) for t in tasks}
    qtype_counts = dict(sorted(Counter(qt_map[tid] for tid in selected_ids).items()))
    gemini_matched = sum(1 for tid in selected_ids if tid in both_ids)

    meta = {
        "total": len(selected_ids),
        "per_qtype": qtype_counts,
        "complete_pairs": pairs_included,
        "all_qtypes_had_14_both_modes": all_have_enough_both,
        "gemini_both_mode_overlap": gemini_matched,
    }
    return selected_ids, meta


def main() -> int:
    tasks_path = REPO_ROOT / "data" / "full_dataset" / "tasks.jsonl"
    results_path = REPO_ROOT / "reports" / "results.jsonl"
    out_path = REPO_ROOT / "data" / "eval_subset.json"

    subset_ids, meta = build_eval_subset(tasks_path, results_path)
    payload = json.dumps(subset_ids, indent=2) + "\n"
    out_path.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    print(f"Wrote {out_path} ({meta['total']} tasks, {meta['complete_pairs']} complete pairs)")
    print(f"Per-qtype counts: {meta['per_qtype']}")
    print(
        f"All qtypes >=14 both-mode gemini-2.5-flash? {meta['all_qtypes_had_14_both_modes']} "
        f"(overlap={meta['gemini_both_mode_overlap']}/{meta['total']})"
    )
    print(f"sha256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
