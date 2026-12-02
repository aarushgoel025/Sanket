"""Tests for blind human-audit packet generator and dual-auditor scoring tools."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from scripts.audit_make import generate_audit_packet
from scripts.audit_score import cohens_kappa, score_audit


def test_cohens_kappa_hand_computed() -> None:
    """Verify Cohen's kappa on hand-computed agreement tables."""
    # Hand-computed 4-item example:
    # A = [LEFT, LEFT, RIGHT, RIGHT], B = [LEFT, RIGHT, RIGHT, RIGHT]
    # p_o = 3/4 = 0.75
    # A: 2 LEFT (0.5), 2 RIGHT (0.5); B: 1 LEFT (0.25), 3 RIGHT (0.75)
    # p_e = 0.5*0.25 + 0.5*0.75 = 0.125 + 0.375 = 0.5
    # kappa = (0.75 - 0.5) / (1.0 - 0.5) = 0.5
    assert (
        cohens_kappa(["LEFT", "LEFT", "RIGHT", "RIGHT"], ["LEFT", "RIGHT", "RIGHT", "RIGHT"]) == 0.5
    )
    assert cohens_kappa(["AHEAD", "LEFT"], ["AHEAD", "LEFT"]) == 1.0
    assert cohens_kappa([], []) == 0.0


def test_audit_sheet_contains_no_gold_leakage(tmp_path: Path) -> None:
    """audit_sheet.html must be byte-identical regardless of gold values (zero gold leakage)."""
    img_dir = tmp_path / "images"
    img_dir.mkdir(parents=True)
    img_a = img_dir / "t1.png"
    img_b = img_dir / "t2.png"
    img_a.write_bytes(b"fake_png_1")
    img_b.write_bytes(b"fake_png_2")

    human_csv = tmp_path / "human_audit.csv"
    human_csv.write_text("task_id,status,notes\n", encoding="utf-8")

    tasks_1 = tmp_path / "tasks_1.jsonl"
    tasks_2 = tmp_path / "tasks_2.jsonl"
    row1 = {
        "task_id": "t_01",
        "qtype": "DIRECT",
        "question": "Which way to Exit?",
        "gold": "LEFT",
        "image_path": str(img_a),
    }
    row2 = {
        "task_id": "t_02",
        "qtype": "CLOSURE",
        "question": "Can you reach Lift?",
        "gold": "CLOSED",
        "image_path": str(img_b),
    }
    tasks_1.write_text(json.dumps(row1) + "\n" + json.dumps(row2) + "\n", encoding="utf-8")

    row1_alt = dict(row1, gold="BACK_RIGHT")
    row2_alt = dict(row2, gold="NOT_INDICATED")
    tasks_2.write_text(json.dumps(row1_alt) + "\n" + json.dumps(row2_alt) + "\n", encoding="utf-8")

    out1 = tmp_path / "audit1"
    out2 = tmp_path / "audit2"
    generate_audit_packet(tasks_1, human_csv, out1, per_qtype=1, seed=2026, repo_root=tmp_path)
    generate_audit_packet(tasks_2, human_csv, out2, per_qtype=1, seed=2026, repo_root=tmp_path)

    html1 = (out1 / "audit_sheet.html").read_text(encoding="utf-8")
    html2 = (out2 / "audit_sheet.html").read_text(encoding="utf-8")
    assert html1 == html2
    assert "t_01" in html1 and "t_02" in html1
    assert "gold" not in html1.lower()


def test_audit_score_appends_with_existing_columns(tmp_path: Path) -> None:
    """score_audit computes accuracy/kappa and appends to human_audit.csv using existing schema."""
    a_csv = tmp_path / "auditor_A.csv"
    b_csv = tmp_path / "auditor_B.csv"
    key_json = tmp_path / "audit_key.json"
    human_csv = tmp_path / "human_audit.csv"

    human_csv.write_text("task_id,status,notes\nt0,pass,existing\n", encoding="utf-8")
    key_json.write_text(json.dumps({"t1": "LEFT", "t2": "RIGHT"}), encoding="utf-8")

    with open(a_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["task_id", "answer", "ambiguous", "notes"])
        w.writeheader()
        w.writerow({"task_id": "t1", "answer": "LEFT", "ambiguous": "0", "notes": ""})
        w.writerow({"task_id": "t2", "answer": "RIGHT", "ambiguous": "1", "notes": "blurry"})

    with open(b_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["task_id", "answer", "ambiguous", "notes"])
        w.writeheader()
        w.writerow({"task_id": "t1", "answer": "LEFT", "ambiguous": "0", "notes": ""})
        w.writerow({"task_id": "t2", "answer": "AHEAD", "ambiguous": "0", "notes": ""})

    res = score_audit(a_csv, b_csv, key_json, human_csv)
    assert res["a_correct"] == 2
    assert res["b_correct"] == 1
    assert res["ambiguous_count"] == 1
    assert res["appended"] == 2

    with open(human_csv, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3
    assert rows[1]["task_id"] == "t1" and rows[1]["status"] == "pass"
    assert rows[2]["task_id"] == "t2" and rows[2]["status"] == "fail"
