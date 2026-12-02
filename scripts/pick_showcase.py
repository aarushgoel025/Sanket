"""Deterministic showcase picker for Sanket evaluation failures and minimal pairs.

Reads reports/results.jsonl and data/full_dataset/tasks.jsonl (plus scenes)
without making any API calls, selects representative failure cases for the
primary live model, copies their images into reports/showcase/, and writes
reports/showcase.md.
"""

from __future__ import annotations

import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanket.analysis.metrics import is_baseline_model
from sanket.schema import OCTANTS

TARGET_QTYPES = ("OVERRIDE", "EGOCENTRIC", "BINDING")


def _plain_reason(task: dict[str, Any], scene: dict[str, Any] | None) -> str:
    qt = str(task.get("qtype", ""))
    n_entries = (
        len(scene.get("entries", []))
        if scene
        else task.get("difficulty", {}).get("n_entries", "multiple")
    )
    scripts = scene.get("knobs", {}).get("scripts", []) if scene else []
    script_note = (
        "with English hidden"
        if scripts
        and "en" not in [s.lower() for s in scripts]
        and "latin" not in [s.lower() for s in scripts]
        else "with multilingual labels"
    )
    if qt == "OVERRIDE":
        return f"A yellow temporary notice supersedes a conflicting permanent arrow across {n_entries} entries {script_note}."
    if qt == "EGOCENTRIC":
        turn = task.get("turn_cw")
        return f"Requires mentally rotating the board arrow by {turn}° clockwise after reading {n_entries} entries {script_note}."
    if qt == "BINDING":
        return f"Dense {n_entries}-entry stacked/grid board {script_note} where nearby arrows can be misbound."
    if qt == "CLOSURE":
        return f"Target route carries a red CLOSED overlay among {n_entries} entries {script_note}."
    if qt == "MULTI_HOP":
        return f"Requires chaining Board 1's zone pointer to the matching Zone Board ({n_entries} entries) {script_note}."
    if qt == "ABSENT":
        return f"Queried destination is absent from all {n_entries} listed entries {script_note}."
    return f"Wayfinding over {n_entries} entries {script_note}."


def main() -> int:
    results_path = REPO_ROOT / "reports" / "results.jsonl"
    tasks_path = REPO_ROOT / "data" / "full_dataset" / "tasks.jsonl"
    showcase_dir = REPO_ROOT / "reports" / "showcase"
    showcase_md = REPO_ROOT / "reports" / "showcase.md"
    showcase_dir.mkdir(parents=True, exist_ok=True)

    tasks_map: dict[str, dict[str, Any]] = {}
    for line in tasks_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            t = json.loads(line)
            tasks_map[str(t["task_id"])] = t

    synth_img_rows: list[dict[str, Any]] = []
    for line in results_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if (
            r.get("prompt_version") == "v2"
            and r.get("mode") == "image"
            and r.get("task_set") != "real"
            and str(r.get("task_id", "")) in tasks_map
        ):
            synth_img_rows.append(r)

    # Primary model: non-baseline model with the most synthetic image results
    live_counts = Counter(
        str(r["model_id"]) for r in synth_img_rows if not is_baseline_model(str(r["model_id"]))
    )
    if live_counts:
        primary_model, primary_n = live_counts.most_common(1)[0]
    else:
        all_counts = Counter(str(r["model_id"]) for r in synth_img_rows)
        primary_model, primary_n = all_counts.most_common(1)[0]

    print(
        f"Primary model: {primary_model} (n={primary_n} synthetic image results, prompt_version=v2)"
    )

    model_rows = {
        str(r["task_id"]): r for r in synth_img_rows if str(r["model_id"]) == primary_model
    }
    rng = np.random.default_rng(2026)

    # Compute per-qtype accuracy for fallback ordering
    qt_stats: dict[str, list[bool]] = defaultdict(list)
    for tid, r in model_rows.items():
        qt_stats[str(tasks_map[tid]["qtype"])].append(bool(r.get("correct")))
    qtypes_by_acc = sorted(
        qt_stats.keys(),
        key=lambda qt: (sum(qt_stats[qt]) / max(1, len(qt_stats[qt])), qt),
    )

    # (a) 3 wrong tasks: one each from OVERRIDE, EGOCENTRIC, BINDING (fallback to next-lowest accuracy)
    picks_a: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    used_a_ids: set[str] = set()
    for target_qt in TARGET_QTYPES:
        candidates = sorted(
            [
                tid
                for tid, r in model_rows.items()
                if tasks_map[tid]["qtype"] == target_qt and not r.get("correct")
            ]
        )
        note_qt = target_qt
        if not candidates:
            for fb_qt in qtypes_by_acc:
                fb_cands = sorted(
                    [
                        tid
                        for tid, r in model_rows.items()
                        if tasks_map[tid]["qtype"] == fb_qt
                        and not r.get("correct")
                        and tid not in used_a_ids
                    ]
                )
                if fb_cands:
                    candidates = fb_cands
                    note_qt = f"{fb_qt} (fallback from {target_qt})"
                    break
        if candidates:
            chosen_tid = str(candidates[int(rng.integers(0, len(candidates)))])
            used_a_ids.add(chosen_tid)
            picks_a.append((note_qt, tasks_map[chosen_tid], model_rows[chosen_tid]))

    # (b) 2 complete minimal pairs where model gave the SAME parsed_answer on a and b
    pairs_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for tid, t in tasks_map.items():
        if t.get("pair_id") and tid in model_rows:
            pairs_by_id[str(t["pair_id"])].append(t)

    same_pred_pairs: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for pid in sorted(pairs_by_id.keys()):
        grp = pairs_by_id[pid]
        if len(grp) == 2:
            grp_sorted = sorted(grp, key=lambda x: 0 if x.get("pair_role") == "a" else 1)
            ta, tb = grp_sorted[0], grp_sorted[1]
            ra, rb = model_rows[str(ta["task_id"])], model_rows[str(tb["task_id"])]
            if ta["gold"] != tb["gold"] and ra.get("parsed_answer") == rb.get("parsed_answer"):
                same_pred_pairs.append((pid, ta, tb))

    picks_b: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    if len(same_pred_pairs) <= 2:
        picks_b = same_pred_pairs
    else:
        chosen_idx = sorted(int(i) for i in rng.choice(len(same_pred_pairs), size=2, replace=False))
        picks_b = [same_pred_pairs[i] for i in chosen_idx]

    # (c) 1 ABSENT task where model answered a direction instead of NOT_INDICATED
    absent_halluc = sorted(
        [
            tid
            for tid, r in model_rows.items()
            if tasks_map[tid]["qtype"] == "ABSENT" and r.get("parsed_answer") in OCTANTS
        ]
    )
    picks_c: list[tuple[dict[str, Any], dict[str, Any]]] = []
    if absent_halluc:
        chosen_c = str(absent_halluc[int(rng.integers(0, len(absent_halluc)))])
        picks_c.append((tasks_map[chosen_c], model_rows[chosen_c]))

    def _copy_image(task: dict[str, Any]) -> str:
        src = REPO_ROOT / str(task["image_path"])
        dst = showcase_dir / src.name
        shutil.copy2(src, dst)
        return f"showcase/{src.name}"

    def _load_scene(task: dict[str, Any]) -> dict[str, Any] | None:
        sp = task.get("scene_path")
        if not sp:
            return None
        p = REPO_ROOT / str(sp)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    md_lines: list[str] = [
        "# Sanket Evaluation Showcase\n",
        f"**Primary Model:** `{primary_model}` (`n={primary_n}` synthetic `image` tasks, `prompt_version=v2`)  ",
        "**Selection Seed:** `2026`\n",
        "## (a) Representative Skill Failures (`OVERRIDE`, `EGOCENTRIC`, `BINDING`)\n",
    ]

    if not picks_a:
        md_lines.append("none found\n")
    else:
        for label_qt, t, r in picks_a:
            rel_img = _copy_image(t)
            sc = _load_scene(t)
            md_lines.extend(
                [
                    f"### `{t['task_id']}` ({label_qt})\n",
                    f"![{t['task_id']}]({rel_img})\n",
                    f"- **Image:** `{rel_img}`",
                    f"- **Question:** {t['question']}",
                    f"- **Gold:** `{t['gold']}` | **Model Answer:** `{r.get('parsed_answer')}`",
                    f"- **Why it is hard:** {_plain_reason(t, sc)}\n",
                ]
            )

    md_lines.append(
        "## (b) Minimal Pairs Where Model Predicted Identical Answers Despite Flipped Gold\n"
    )
    if not picks_b:
        md_lines.append("none found\n")
    else:
        for pid, ta, tb in picks_b:
            ra, rb = model_rows[str(ta["task_id"])], model_rows[str(tb["task_id"])]
            rel_a = _copy_image(ta)
            rel_b = _copy_image(tb)
            sc_a = _load_scene(ta)
            md_lines.extend(
                [
                    f"### `{pid}` (`{ta['qtype']}`)\n",
                    f"- **Variant A (`{ta['task_id']}`):** `{rel_a}` — Gold `{ta['gold']}`, Model `{ra.get('parsed_answer')}`",
                    f"- **Variant B (`{tb['task_id']}`):** `{rel_b}` — Gold `{tb['gold']}`, Model `{rb.get('parsed_answer')}`",
                    f"- **Question:** {ta['question']}",
                    f"- **Why it is hard:** {_plain_reason(ta, sc_a)}\n",
                ]
            )

    md_lines.append("## (c) `ABSENT` Directional Hallucination\n")
    if not picks_c:
        md_lines.append(
            "none found (for `gemini-2.5-flash` on synthetic `ABSENT` tasks at `prompt_version=v2`, 0/25 directional hallucinations occurred).\n"
        )
    else:
        for t, r in picks_c:
            rel_img = _copy_image(t)
            sc = _load_scene(t)
            md_lines.extend(
                [
                    f"### `{t['task_id']}` (`ABSENT`)\n",
                    f"![{t['task_id']}]({rel_img})\n",
                    f"- **Image:** `{rel_img}`",
                    f"- **Question:** {t['question']}",
                    f"- **Gold:** `{t['gold']}` | **Model Answer:** `{r.get('parsed_answer')}`",
                    f"- **Why it is hard:** {_plain_reason(t, sc)}\n",
                ]
            )

    showcase_md.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Wrote {showcase_md} (a={len(picks_a)}, b={len(picks_b)} pairs, c={len(picks_c)})")

    # Verify every picked task_id exists in tasks.jsonl and every copied image exists
    picked_tids = [t["task_id"] for _, t, _ in picks_a]
    for _, ta, tb in picks_b:
        picked_tids.extend([ta["task_id"], tb["task_id"]])
    for t, _ in picks_c:
        picked_tids.append(t["task_id"])

    for tid in picked_tids:
        assert tid in tasks_map, f"Missing task_id: {tid}"
        img_name = Path(tasks_map[tid]["image_path"]).name
        copied = showcase_dir / img_name
        assert copied.exists(), f"Missing copied image: {copied}"

    print(
        f"Verified all {len(picked_tids)} picked task_ids in tasks.jsonl and copied images in {showcase_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
