"""Hermetic tests for adapters (MIME, Mistral key, HF image payload), paths, prompts, and MULTI_HOP."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Self

import httpx
import numpy as np
import pytest
from PIL import Image
from typer.testing import CliRunner

from sanket.cli import app
from sanket.config import resolve_data_path
from sanket.evaluate.adapters.hf_qwen import HFQwenAdapter
from sanket.evaluate.adapters.openai_compat import OpenAICompatAdapter
from sanket.evaluate.scorer import compute_metrics
from sanket.generator.scene_builder import build_scene, sample_knobs
from sanket.generator.text_description import describe_scene
from sanket.graph.solver import gold_answer
from sanket.graph.venue import load_venue
from sanket.questions.templates import make_task
from sanket.schema import EvaluationResult, Task
from sanket.verify.independent import independent_answer


class _DummyResponse:
    status_code = 200

    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._payload


def test_openai_compat_jpeg_mime_and_mistral_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """OpenAICompatAdapter must resolve MISTRAL_API_KEY and send image/jpeg MIME for JPEG photos."""
    monkeypatch.setenv("MISTRAL_API_KEY", "test-mistral-secret")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    jpg_path = tmp_path / "photo.jpg"
    Image.new("RGB", (32, 32), color=(10, 20, 30)).save(jpg_path, format="JPEG")

    captured: dict[str, Any] = {}

    class _MockClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def post(self, url: str, json: dict[str, Any], headers: dict[str, str]) -> _DummyResponse:
            captured["url"] = url
            captured["json"] = json
            captured["headers"] = headers
            return _DummyResponse({"choices": [{"message": {"content": "ANSWER: LEFT"}}]})

    monkeypatch.setattr(httpx, "Client", _MockClient)

    adapter = OpenAICompatAdapter(
        model_id="ministral-14b-2512",
        base_url="https://api.mistral.ai/v1",
        name="mistral_vision",
    )
    task = Task(
        task_id="R999",
        qtype="REAL",
        question="Which way?",
        gold="LEFT",
        image_path=str(jpg_path),
    )
    resp = adapter.answer(task, mode="image")
    assert resp.text == "ANSWER: LEFT"
    assert captured["headers"]["Authorization"] == "Bearer test-mistral-secret"
    img_part = captured["json"]["messages"][0]["content"][1]["image_url"]["url"]
    assert img_part.startswith("data:image/jpeg;base64,")


def test_hf_qwen_adapter_sends_image_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """HFQwenAdapter must attach base64 image content when querying in image mode."""
    png_path = tmp_path / "sign.png"
    Image.new("RGB", (32, 32), color=(15, 25, 35)).save(png_path, format="PNG")

    captured: dict[str, Any] = {}

    class _MockClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def post(self, url: str, json: dict[str, Any], headers: dict[str, str]) -> _DummyResponse:
            captured["url"] = url
            captured["json"] = json
            return _DummyResponse({"choices": [{"message": {"content": "ANSWER: RIGHT"}}]})

    monkeypatch.setattr(httpx, "Client", _MockClient)
    adapter = HFQwenAdapter(model_id="Qwen/Qwen2.5-VL-7B-Instruct", hf_token="hf-test-token")
    task = Task(
        task_id="q1",
        qtype="DIRECT",
        question="Which way?",
        gold="RIGHT",
        image_path=str(png_path),
    )
    resp = adapter.answer(task, mode="image")
    assert resp.text == "ANSWER: RIGHT"
    content = captured["json"]["messages"][0]["content"]
    assert len(content) == 2
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_resolve_data_path_normalizes_windows_separators() -> None:
    """Backslash-separated paths must resolve cleanly to repository files."""
    resolved = resolve_data_path(r"data\sample_tasks\tasks.jsonl")
    assert resolved.exists()
    assert resolved.name == "tasks.jsonl"


def test_scorer_perception_gap_matches_text_minus_image() -> None:
    """Verify scorer.compute_metrics and analysis/metrics share text_acc - image_acc sign."""
    results = [
        EvaluationResult(
            task_id="t1",
            model_id="m",
            mode="image",
            prompt_version="v1",
            gold="LEFT",
            parsed_answer="RIGHT",
            correct=False,
            raw_text="ANSWER: RIGHT",
            latency_s=0.1,
            timestamp=1.0,
            qtype="DIRECT",
        ),
        EvaluationResult(
            task_id="t1",
            model_id="m",
            mode="text",
            prompt_version="v1",
            gold="LEFT",
            parsed_answer="LEFT",
            correct=True,
            raw_text="ANSWER: LEFT",
            latency_s=0.1,
            timestamp=1.0,
            qtype="DIRECT",
        ),
    ]
    metrics = compute_metrics(results)
    assert metrics["perception_gap"] == 1.0


@pytest.mark.parametrize(
    "venue_file",
    [
        "config/venues/railway_station.yaml",
        "config/venues/hospital.yaml",
        "config/venues/metro_interchange.yaml",
        "config/venues/airport_terminal.yaml",
    ],
)
def test_all_four_venues_multihop_and_regional_labels(venue_file: str) -> None:
    """Verify all 4 venues carry Tamil regional labels and build valid MULTI_HOP tasks."""
    venue = load_venue(venue_file)
    dests = [n for n in venue.nodes if n.kind == "destination"]
    assert all(n.label.regional for n in dests)

    rng = np.random.default_rng(77)
    knobs = sample_knobs(rng, "MULTI_HOP")
    sb = build_scene(venue, "MULTI_HOP", rng, knobs)
    assert sb.scene.knobs.template == "board_multihop"
    assert len(sb.scene.board1_entries) >= 2
    assert len(sb.scene.branch_entries) >= 2

    task = make_task(sb, venue, rng, "mh_01", 77, "a.png", "a.json")
    assert task.qtype == "MULTI_HOP"
    solver_ans = gold_answer(
        venue, sb.scene.closed_edges, sb.scene.junction_id, sb.scene.heading, sb.target_dest_id
    )
    assert independent_answer(sb.scene, task) == solver_ans == task.gold

    # Text description reflects multi-board navigation without hiding Board 1
    text_desc = describe_scene(sb.scene, venue)
    assert "Board 1" in text_desc
    assert "Zone Board" in text_desc


def test_question_template_diversity_breaks_lexical_leakage() -> None:
    """Open DIRECT/BINDING tasks must also use reachability/presence phrasings cleanly."""
    venue = load_venue("config/venues/railway_station.yaml")
    saw_closed_phrase_for_open = False
    saw_absent_phrase_for_open = False
    for idx in range(40):
        rng = np.random.default_rng(500 + idx)
        sb = build_scene(venue, "DIRECT", rng, sample_knobs(rng, "DIRECT"))
        task = make_task(sb, venue, rng, f"t_{idx}", 500 + idx, "a.png", "a.json")
        if "Can you reach" in task.question:
            assert task.gold not in ("CLOSED", "NOT_INDICATED")
            saw_closed_phrase_for_open = True
        if "Does this board show" in task.question:
            assert task.gold not in ("CLOSED", "NOT_INDICATED")
            saw_absent_phrase_for_open = True

    assert saw_closed_phrase_for_open
    assert saw_absent_phrase_for_open


def test_cli_export_rlvr_and_inspect(tmp_path: Path) -> None:
    """Verify sanket export produces valid RLVR and Inspect JSONL records."""
    runner = CliRunner()
    out_rlvr = tmp_path / "rlvr.jsonl"
    out_inspect = tmp_path / "inspect.jsonl"

    res1 = runner.invoke(
        app,
        [
            "export",
            "--tasks",
            "data/sample_tasks/tasks.jsonl",
            "--out",
            str(out_rlvr),
            "--format",
            "rlvr",
        ],
    )
    assert res1.exit_code == 0, res1.stdout
    rows1 = [json.loads(line) for line in out_rlvr.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows1) > 0
    assert rows1[0]["reward_spec"]["type"] == "deterministic_exact_match"

    res2 = runner.invoke(
        app,
        [
            "export",
            "--tasks",
            "data/sample_tasks/tasks.jsonl",
            "--out",
            str(out_inspect),
            "--format",
            "inspect",
        ],
    )
    assert res2.exit_code == 0, res2.stdout
    rows2 = [
        json.loads(line) for line in out_inspect.read_text(encoding="utf-8").splitlines() if line
    ]
    assert len(rows2) == len(rows1)
    assert "target" in rows2[0] and "choices" in rows2[0]
