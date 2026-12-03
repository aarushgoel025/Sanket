import csv
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

from scripts import audit_single_score, make_audit_ui


def _setup_audit_workspace(tmp_path: Path, create_image: bool = True) -> Path:
    img_dir = tmp_path / "data" / "full_dataset" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    img_rel = "data/full_dataset/images/t1.png"
    if create_image:
        Image.new("RGB", (32, 32), color=(255, 255, 255)).save(tmp_path / img_rel)

    tasks_path = tmp_path / "data" / "full_dataset" / "tasks.jsonl"
    task = {
        "task_id": "t1",
        "question": "Where is Gate A?",
        "image_path": img_rel,
        "gold": "AHEAD",
        "qtype": "EGOCENTRIC",
        "skill_tags": ["spatial"],
        "receipt": {"rule": "r1"},
    }
    tasks_path.write_text(json.dumps(task) + "\n", encoding="utf-8")

    audit_dir = tmp_path / "data" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    csv_path = audit_dir / "auditor_A.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["task_id", "answer", "unclear", "notes"])
        writer.writeheader()
        writer.writerow({"task_id": "t1", "answer": "", "unclear": "", "notes": ""})
    return audit_dir / "audit_ui.html"


def test_make_audit_ui_generates_clean_html(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out_html = _setup_audit_workspace(tmp_path, create_image=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["make_audit_ui.py"])

    make_audit_ui.main()

    html = out_html.read_text(encoding="utf-8")
    assert "t1" in html
    assert "Where is Gate A?" in html
    for forbidden in ("gold", "qtype", "skill_tags", "receipt"):
        assert forbidden not in html


def test_make_audit_ui_missing_image_exits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _setup_audit_workspace(tmp_path, create_image=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["make_audit_ui.py"])

    with pytest.raises(SystemExit) as exc_info:
        make_audit_ui.main()
    assert exc_info.value.code != 0


def test_audit_single_score_reports_accuracy_and_wrong(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    audit_dir = tmp_path / "data" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    key_path = audit_dir / "audit_key.json"
    key_path.write_text(
        json.dumps({"t1": "AHEAD", "t2": "LEFT"}),
        encoding="utf-8",
    )

    csv_path = audit_dir / "auditor_A.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["task_id", "answer", "unclear", "notes"])
        writer.writeheader()
        writer.writerow({"task_id": "t1", "answer": "AHEAD", "unclear": "no", "notes": ""})
        writer.writerow({"task_id": "t2", "answer": "RIGHT", "unclear": "no", "notes": "misread"})

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["audit_single_score.py", str(csv_path)])

    audit_single_score.main()

    report = (audit_dir / "single_annotator_report.md").read_text(encoding="utf-8")
    assert "1/2" in report
    assert "t2" in report
    assert "RIGHT" in report
    assert "LEFT" in report
