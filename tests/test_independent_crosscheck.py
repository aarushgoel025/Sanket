"""Cross-check tests proving sanket/verify/independent.py is genuinely independent."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from sanket.graph.orientation import apply_turn, norm, to_octant
from sanket.schema import OCTANTS, Scene, Task
from sanket.verify.independent import _independent_octant, independent_answer

BOUNDARY_ANGLES = (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)


def test_independent_has_no_sanket_graph_import() -> None:
    """independent.py source must contain zero imports from the graph package."""
    src = Path("sanket/verify/independent.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith("sanket.graph"), alias.name
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            assert not mod.startswith("sanket.graph"), mod
    assert "sanket.graph" not in src


@pytest.mark.parametrize("turn_cw", [0, 90, 180, 270])
def test_all_integer_angles_and_turns_crosscheck(turn_cw: int) -> None:
    """Every integer angle 0..359 agrees with orientation.py on 45-deg multiples and nearest octant."""
    for angle in range(360):
        got = _independent_octant(angle, turn_cw)
        if angle % 45 == 0:
            expected = to_octant(apply_turn(angle, turn_cw))
            assert got == expected
        else:
            # Nearest 45-deg octant (no integer angle is an exact 22.5-deg midpoint)
            rel = norm(angle - turn_cw)
            nearest_idx = int((rel + 22.5) // 45) % 8
            assert got == OCTANTS[nearest_idx]


@pytest.mark.parametrize("turn_cw", [0, 90, 180, 270])
def test_boundary_angles_plus_minus_epsilon(turn_cw: int) -> None:
    """Boundary midpoints (22.5 + 45*k) +/- 0.001 resolve cleanly to adjacent octants."""
    for boundary in BOUNDARY_ANGLES:
        below = _independent_octant(boundary - 0.001, turn_cw)
        above = _independent_octant(boundary + 0.001, turn_cw)

        base_below = int((boundary - 22.5) // 45) % 8
        expected_below = to_octant(apply_turn(base_below * 45, turn_cw))
        expected_above = to_octant(apply_turn(((base_below + 1) % 8) * 45, turn_cw))

        assert below == expected_below
        assert above == expected_above
        assert below != above


def test_independent_matches_gold_for_all_full_dataset_tasks() -> None:
    """Every task in data/full_dataset/tasks.jsonl must satisfy independent_answer == task.gold."""
    tasks_path = Path("data/full_dataset/tasks.jsonl")
    assert tasks_path.exists(), "data/full_dataset/tasks.jsonl must exist"

    checked = 0
    for line in tasks_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        task = Task.model_validate_json(line)
        scene = Scene.model_validate_json(Path(task.scene_path).read_text(encoding="utf-8"))
        assert independent_answer(scene, task) == task.gold, f"Mismatch on {task.task_id}"
        checked += 1

    assert checked == 267
