"""Unit tests for Click BearingParamType and CLI --direction filtering."""

import json
from pathlib import Path

import click
import pytest
from typer.testing import CliRunner

from sanket.cli import app
from sanket.questions.options import BEARING, BearingParamType
from sanket.schema import ANSWER_OPTIONS


def test_bearing_param_type_valid_and_invalid() -> None:
    """Verify BEARING parses canonical octants, degrees, and rejects invalid values."""
    param = BearingParamType()
    assert param.convert("AHEAD", None, None) == 0
    assert param.convert("ahead_right", None, None) == 45
    assert param.convert("ahead-left", None, None) == 315
    assert param.convert(90, None, None) == 90
    assert param.convert("225", None, None) == 225

    for bad in (42, 360, -45, True, "north", "forward"):
        with pytest.raises(click.BadParameter):
            param.convert(bad, None, None)

    assert BEARING.name == "bearing"


def test_cli_eval_direction_filter(tmp_path: Path) -> None:
    """Verify sanket eval --direction filters tasks using BearingParamType."""
    tasks_file = tmp_path / "tasks.jsonl"
    out_file = tmp_path / "results.jsonl"

    tasks_data = [
        {
            "task_id": "t_right",
            "qtype": "DIRECT",
            "question": "Which way to Ticket Counter?",
            "options": list(ANSWER_OPTIONS),
            "gold": "RIGHT",
            "image_path": "dummy_1.png",
            "scene_path": "dummy_1.json",
            "target_dest_id": "d_ticket",
        },
        {
            "task_id": "t_ahead",
            "qtype": "DIRECT",
            "question": "Which way to Platform 3?",
            "options": list(ANSWER_OPTIONS),
            "gold": "AHEAD",
            "image_path": "dummy_2.png",
            "scene_path": "dummy_2.json",
            "target_dest_id": "d_p3",
        },
    ]
    tasks_file.write_text("\n".join(json.dumps(t) for t in tasks_data) + "\n", encoding="utf-8")

    runner = CliRunner()

    # Filter using alias name
    res = runner.invoke(
        app,
        [
            "eval",
            "--tasks",
            str(tasks_file),
            "--models",
            "oracle",
            "--modes",
            "image",
            "--direction",
            "RIGHT",
            "--out",
            str(out_file),
        ],
    )
    assert res.exit_code == 0, res.stdout
    assert "Direction filter active: RIGHT (90°)" in res.stdout
    assert "Total Trials: 1 | Correct: 1" in res.stdout

    # Filter using numeric degree string
    res_deg = runner.invoke(
        app,
        [
            "eval",
            "--tasks",
            str(tasks_file),
            "--models",
            "oracle",
            "--modes",
            "image",
            "--direction",
            "0",
            "--out",
            str(tmp_path / "results_deg.jsonl"),
        ],
    )
    assert res_deg.exit_code == 0, res_deg.stdout
    assert "Direction filter active: AHEAD (0°)" in res_deg.stdout
    assert "Total Trials: 1 | Correct: 1" in res_deg.stdout

    # Invalid bearing must exit non-zero cleanly
    res_bad = runner.invoke(
        app,
        [
            "eval",
            "--tasks",
            str(tasks_file),
            "--direction",
            "NORTH",
        ],
    )
    assert res_bad.exit_code != 0
