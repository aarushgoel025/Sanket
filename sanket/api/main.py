"""Sanket FastAPI Backend Server.

Provides REST endpoints for the React+Vite frontend demo:
- Task inspection and filtering across sample tasks.
- Live procedural signboard generation and dual-path verification.
- Model evaluation via fake/real adapters with SQLite caching.
- Interactive venue topology and route calculation for SVG rendering.
- Benchmark findings, publication figures (F1-F6), and failure gallery with consequence stories.
"""

from __future__ import annotations

import io
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

# Ensure Matplotlib config directory is writable before importing matplotlib
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "sanket_mpl"))
Path(os.environ["MPLCONFIGDIR"]).mkdir(parents=True, exist_ok=True)

import matplotlib

matplotlib.use("Agg")

import networkx as nx
import numpy as np
import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from demo.utils import (
    CONSEQUENCES_FILE,
    FULL_TASKS_FILE,
    REPO_ROOT,
    SAMPLE_TASKS_FILE,
    get_minimal_pairs,
    get_venue_map,
    load_scene,
    load_tasks,
    plot_venue_route,
    query_model,
)
from sanket.analysis.failure_gallery import select_curated_failures
from sanket.analysis.heatmaps import compute_figure_takeaways
from sanket.analysis.metrics import (
    compute_hallucination_rate,
    compute_overall_metrics,
    compute_pair_consistency,
    compute_perception_gap,
    is_baseline_model,
    load_dataset_and_results,
    load_tasks_map,
)
from sanket.generator.augment import augment
from sanket.generator.renderer import render_scene
from sanket.generator.scene_builder import RejectScene, build_scene, sample_knobs
from sanket.graph.solver import AmbiguousRoute, build_graph
from sanket.questions.templates import make_task
from sanket.schema import Task
from sanket.verify.fidelity import fidelity_ok
from sanket.verify.independent import independent_answer
from sanket.verify.receipt import build_receipt
from sanket.verify.visibility import visibility_ok

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Sanket Benchmark API",
    description="Backend REST API for Sanket Multimodal Wayfinding Benchmark",
    version="1.0.0",
)

# Enable CORS for local Vite development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Generated live tasks directory
GENERATED_DIR = REPO_ROOT / "data" / "generated"
GENERATED_IMAGES_DIR = GENERATED_DIR / "images"
GENERATED_SCENES_DIR = GENERATED_DIR / "scenes"
GENERATED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_SCENES_DIR.mkdir(parents=True, exist_ok=True)

# In-memory store for newly generated tasks
live_tasks: dict[str, Task] = {}

# Mount static asset directories
full_img_dir = REPO_ROOT / "data" / "full_dataset" / "images"
if full_img_dir.exists():
    app.mount("/static/full_images", StaticFiles(directory=str(full_img_dir)), name="full_images")

sample_img_dir = REPO_ROOT / "data" / "sample_tasks" / "images"
if sample_img_dir.exists():
    app.mount(
        "/static/sample_images", StaticFiles(directory=str(sample_img_dir)), name="sample_images"
    )

figures_dir = REPO_ROOT / "reports" / "figures"
if figures_dir.exists():
    app.mount("/static/figures", StaticFiles(directory=str(figures_dir)), name="figures")

real_photos_dir = REPO_ROOT / "data" / "real_photos" / "images"
if real_photos_dir.exists():
    app.mount(
        "/static/real_images", StaticFiles(directory=str(real_photos_dir)), name="real_images"
    )

app.mount(
    "/static/generated_images",
    StaticFiles(directory=str(GENERATED_IMAGES_DIR)),
    name="generated_images",
)


# -----------------------------------------------------------------------------
# Data Models
# -----------------------------------------------------------------------------
class GenerateRequest(BaseModel):
    venue_id: str = "railway_station"
    qtype: str = "DIRECT"
    seed: int = 42
    n_entries: int = 4
    perspective_deg: float = 10.0
    clutter: int = 4
    blur: float = 0.5
    noise: float = 0.005
    lighting: float = 0.1
    occlusion: float = 0.05
    jpeg_quality: int = 95
    template: str = ""
    scripts: list[str] = ["en", "hi"]


class AskRequest(BaseModel):
    task_id: str
    model_name: str = "oracle"
    mode: str = "image"
    prompt_version: str = "v2"


# -----------------------------------------------------------------------------
# Endpoints: Venues & Graphs
# -----------------------------------------------------------------------------
@app.get("/api/venues")
def list_venues() -> list[dict[str, Any]]:
    """List all configured venues with descriptions."""
    venues = get_venue_map()
    return [
        {
            "id": v.id,
            "name": v.name,
            "node_count": len(v.nodes),
            "edge_count": len(v.edges),
            "junctions": [n.id for n in v.nodes if n.kind == "junction"],
            "destinations": [n.id for n in v.nodes if n.kind == "destination"],
        }
        for v in venues.values()
    ]


@app.get("/api/venues/{venue_id}/graph")
def get_venue_graph_data(venue_id: str) -> dict[str, Any]:
    """Return nodes with normalized 2D coordinates and edges for SVG rendering."""
    venues = get_venue_map()
    if venue_id not in venues:
        raise HTTPException(status_code=404, detail=f"Venue '{venue_id}' not found")

    venue = venues[venue_id]
    G = build_graph(venue)
    pos = nx.spring_layout(G, seed=42, k=1.8 / max(1.0, len(G.nodes) ** 0.5))

    # Normalize positions into an 800x500 viewport with padding
    xs = [coord[0] for coord in pos.values()]
    ys = [coord[1] for coord in pos.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max(1e-5, max_x - min_x)
    span_y = max(1e-5, max_y - min_y)

    nodes_data = []
    for node in venue.nodes:
        if node.id in pos:
            raw_x, raw_y = pos[node.id]
            norm_x = 80 + ((raw_x - min_x) / span_x) * 640
            norm_y = 60 + ((raw_y - min_y) / span_y) * 380
            nodes_data.append(
                {
                    "id": node.id,
                    "label_en": node.label.en,
                    "label_hi": getattr(node.label, "hi", None),
                    "kind": node.kind,
                    "x": round(norm_x, 1),
                    "y": round(norm_y, 1),
                }
            )

    edges_data = []
    for edge in venue.edges:
        edges_data.append(
            {
                "from_node": edge.a,
                "to_node": edge.b,
                "bearing": edge.bearing_ab,
                "length": edge.length,
                "status": edge.status,
            }
        )

    return {
        "venue_id": venue.id,
        "name": venue.name,
        "nodes": nodes_data,
        "edges": edges_data,
    }


# -----------------------------------------------------------------------------
# Endpoints: Tasks
# -----------------------------------------------------------------------------
RESULTS_FILE = REPO_ROOT / "reports" / "results.jsonl"
REAL_TASKS_FILE = REPO_ROOT / "data" / "real_photos" / "real_tasks.jsonl"


def _resolve_path_to_image_url(raw_path: str | Path) -> str:
    """Map an image file path to its mounted FastAPI static URL."""
    p_str = str(raw_path).replace("\\", "/")
    filename = Path(p_str).name
    if "generated" in p_str:
        return f"/static/generated_images/{filename}"
    if "full_dataset" in p_str:
        return f"/static/full_images/{filename}"
    if "sample_tasks" in p_str:
        return f"/static/sample_images/{filename}"
    if "real_photos" in p_str or "images/R" in p_str or filename.startswith("R"):
        return f"/static/real_images/{filename}"
    if (GENERATED_IMAGES_DIR / filename).exists():
        return f"/static/generated_images/{filename}"
    if (full_img_dir / filename).exists():
        return f"/static/full_images/{filename}"
    if (sample_img_dir / filename).exists():
        return f"/static/sample_images/{filename}"
    if (real_photos_dir / filename).exists():
        return f"/static/real_images/{filename}"
    return f"/static/full_images/{filename}"


def _resolve_task_image_url(task: Task) -> str:
    """Map local file path on a Task to accessible static URL."""
    return _resolve_path_to_image_url(task.image_path)


def _task_to_dict(task: Task) -> dict[str, Any]:
    """Serialize task with resolved URLs, scenes, and receipts."""
    data = task.model_dump()
    data["image_url"] = _resolve_task_image_url(task)
    if task.scene_path:
        scene = load_scene(task.scene_path)
        if scene:
            data["scene"] = scene.model_dump()
    return data


@app.get("/api/tasks")
def list_tasks(
    qtype: str | None = Query(None, description="Filter by question type"),
    pair_only: bool = Query(False, description="Filter only tasks with minimal pairs"),
) -> list[dict[str, Any]]:
    """List sample and live generated tasks."""
    sample_tasks = load_tasks()
    all_tasks = sample_tasks + list(live_tasks.values())

    filtered = all_tasks
    if qtype and qtype != "All":
        filtered = [t for t in filtered if t.qtype == qtype]
    if pair_only:
        filtered = [t for t in filtered if t.pair_id]

    return [_task_to_dict(t) for t in filtered]


@app.get("/api/tasks/{task_id}")
def get_task(task_id: str) -> dict[str, Any]:
    """Retrieve full task details, scene configuration, and verification receipt."""
    all_tasks = {t.task_id: t for t in load_tasks()}
    all_tasks.update(live_tasks)

    if task_id not in all_tasks:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")

    task = all_tasks[task_id]
    task_dict = _task_to_dict(task)

    # Attach scene if available
    scene = load_scene(task.scene_path)
    if scene:
        task_dict["scene"] = scene.model_dump()

    return task_dict


@app.get("/api/tasks/{task_id}/route-plot")
def get_task_route_plot(task_id: str):
    """Generate and return Matplotlib route plot PNG for this task."""
    all_tasks = {t.task_id: t for t in load_tasks()}
    all_tasks.update(live_tasks)

    if task_id not in all_tasks:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")

    task = all_tasks[task_id]
    scene = load_scene(task.scene_path)
    venues = get_venue_map()
    venue = venues.get(scene.venue_id if scene else "railway_station", next(iter(venues.values())))

    if not scene:
        raise HTTPException(status_code=404, detail="Scene specification not found for task")

    fig = plot_venue_route(venue, task, scene)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=140)
    import matplotlib.pyplot as plt

    plt.close(fig)
    buf.seek(0)
    return Response(content=buf.getvalue(), media_type="image/png")


# -----------------------------------------------------------------------------
# Endpoints: Live Generation
# -----------------------------------------------------------------------------
@app.post("/api/generate")
def generate_new_task(req: GenerateRequest) -> dict[str, Any]:
    """Procedurally synthesize, render, augment, and dual-verify a brand-new task."""
    venues = get_venue_map()
    if req.venue_id not in venues:
        raise HTTPException(status_code=400, detail=f"Invalid venue_id: {req.venue_id}")

    venue = venues[req.venue_id]
    task_id = f"gen_{req.qtype.lower()}_{req.seed}"

    # Set up deterministic RNG from requested seed
    rng = np.random.default_rng(req.seed)

    # Base sampled knobs or explicit request knobs
    base_knobs = sample_knobs(rng, req.qtype)
    knobs = base_knobs.model_copy(
        update={
            "n_entries": req.n_entries,
            "perspective_deg": req.perspective_deg,
            "clutter": req.clutter,
            "blur": req.blur,
            "noise": req.noise,
            "lighting": req.lighting,
            "occlusion": req.occlusion,
            "jpeg_quality": req.jpeg_quality,
            "template": req.template if req.template else base_knobs.template,
            "scripts": req.scripts if req.scripts else base_knobs.scripts,
        }
    )

    # Deterministic scene building (with retry on rare topological rejections)
    sb = None
    last_exc = None
    for attempt in range(10):
        try:
            attempt_rng = np.random.default_rng(req.seed + attempt * 1000)
            sb = build_scene(venue, req.qtype, attempt_rng, knobs)
            break
        except (RejectScene, AmbiguousRoute, ValueError) as exc:
            last_exc = exc

    if sb is None:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to generate valid scene for venue '{req.venue_id}' and question '{req.qtype}': {last_exc}",
        )

    # Output file paths
    raw_png = GENERATED_IMAGES_DIR / f"{task_id}_raw.png"
    final_png = GENERATED_IMAGES_DIR / f"{task_id}.png"
    scene_path = GENERATED_SCENES_DIR / f"{task_id}.json"

    # Render DOM via Playwright Chromium
    try:
        geo = render_scene(sb.scene, venue, raw_png)
    except (RuntimeError, OSError, ValueError) as exc:
        raw_png.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Playwright rendering failed: {exc}")

    # Check rendering fidelity
    fid_ok, fid_reason = fidelity_ok(sb.scene, geo)

    # Augment image with visual perturbations
    try:
        trans_geo = augment(
            raw_png, geo, sb.scene.knobs, np.random.default_rng(req.seed), final_png
        )
    except (RuntimeError, OSError, ValueError) as exc:
        raw_png.unlink(missing_ok=True)
        final_png.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Image augmentation failed: {exc}")
    finally:
        raw_png.unlink(missing_ok=True)

    # Save scene JSON
    scene_path.write_text(sb.scene.model_dump_json(indent=2), encoding="utf-8")

    # Construct Task
    task = make_task(
        sb=sb,
        venue=venue,
        rng=np.random.default_rng(req.seed),
        task_id=task_id,
        seed=req.seed,
        image_path=final_png.relative_to(REPO_ROOT).as_posix(),
        scene_path=scene_path.relative_to(REPO_ROOT).as_posix(),
    )

    # Solver gold answer vs independent answer & visibility check
    solver_ans = task.gold
    indep_ans = independent_answer(sb.scene, task)
    vis_ok, vis_ratio = visibility_ok(sb.scene, task, trans_geo)

    receipt = build_receipt(
        task=task,
        scene=sb.scene,
        solver_answer=solver_ans,
        independent_answer=indep_ans,
        fidelity=(fid_ok, fid_reason),
        visibility=(vis_ok, vis_ratio),
    )
    task.receipt = receipt

    live_tasks[task_id] = task

    task_dict = _task_to_dict(task)
    task_dict["scene"] = sb.scene.model_dump()
    return task_dict


# -----------------------------------------------------------------------------
# Endpoints: Model Evaluation
# -----------------------------------------------------------------------------
@app.post("/api/ask")
def ask_model(req: AskRequest) -> dict[str, Any]:
    """Query a model adapter (cached or live) on a specific benchmark task."""
    all_tasks = {t.task_id: t for t in load_tasks()}
    all_tasks.update(live_tasks)

    if req.task_id not in all_tasks:
        raise HTTPException(status_code=404, detail=f"Task '{req.task_id}' not found")

    task = all_tasks[req.task_id]

    parsed, is_correct, latency, raw_text, source_tag = query_model(
        task=task,
        model_name=req.model_name,
        mode=req.mode,
        prompt_version=req.prompt_version,
    )

    return {
        "task_id": task.task_id,
        "model_name": req.model_name,
        "mode": req.mode,
        "gold_answer": task.gold,
        "model_answer": parsed,
        "is_correct": is_correct,
        "latency_s": round(latency, 3),
        "raw_response": raw_text,
        "source": source_tag,
    }


# -----------------------------------------------------------------------------
# Endpoints: Minimal Pairs
# -----------------------------------------------------------------------------
@app.get("/api/pairs")
def list_minimal_pairs() -> list[dict[str, Any]]:
    """Return grouped counterfactual minimal pairs with visual deltas."""
    sample_tasks = load_tasks()
    pair_map = get_minimal_pairs(sample_tasks)

    pairs_list = []
    for pid, group in pair_map.items():
        if len(group) == 2:
            task_a = group[0]
            task_b = group[1]
            pairs_list.append(
                {
                    "pair_id": pid,
                    "qtype": task_a.qtype,
                    "task_a": _task_to_dict(task_a),
                    "task_b": _task_to_dict(task_b),
                    "gold_a": task_a.gold,
                    "gold_b": task_b.gold,
                    "golds_differ": task_a.gold != task_b.gold,
                }
            )

    return pairs_list


# -----------------------------------------------------------------------------
# Endpoints: Findings & Figures
# -----------------------------------------------------------------------------
_DISPLAY_MODEL_NAMES = {
    "oracle": "Oracle (Reference)",
    "oracle_test": "Oracle (Test)",
    "random": "Random Baseline",
    "random_baseline": "Random Baseline",
    "always_ahead": "Always AHEAD",
    "always_not_indicated": "Always NOT_INDICATED",
    "gemini-2.5-flash": "Gemini 2.5 Flash",
    "gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite",
    "amazon/nova-lite-v1": "Amazon Nova Lite",
    "qwen/qwen3.7-flash": "Qwen 3.7 Flash",
    "z-ai/glm-5.3-flash": "GLM 5.3 Flash",
    "ministral-14b-2512": "Mistral 14B Vision",
    "nvidia/nemotron-3.5-super-vl:free": "NVIDIA Nemotron 3.5 VL",
    "openai/gpt-4o-mini": "GPT-4o Mini",
    "qwen/qwen3-vl-30b-a3b-instruct": "Qwen3-VL 30B",
}


def _load_results_df():
    """Load consolidated evaluation DataFrame joined with dataset difficulty metadata."""
    synth_tasks = FULL_TASKS_FILE if FULL_TASKS_FILE.exists() else SAMPLE_TASKS_FILE
    return load_dataset_and_results(RESULTS_FILE, synth_tasks)


@app.get("/api/findings")
def get_findings_summary() -> dict[str, Any]:
    """Return benchmark publication figures (F1-F6), live metrics, and KPI summaries."""
    df = _load_results_df()
    takeaways = compute_figure_takeaways(df)

    figure_definitions = [
        {
            "id": "F1",
            "file": "F1_model_skill_heatmap.png",
            "url": "/static/figures/F1_model_skill_heatmap.png",
            "title": "Model Performance Across Wayfinding Skills",
            "takeaway": takeaways["F1"],
        },
        {
            "id": "F2",
            "file": "F2_difficulty_curves.png",
            "url": "/static/figures/F2_difficulty_curves.png",
            "title": "Accuracy Degradation Under Density & Noise",
            "takeaway": takeaways["F2"],
        },
        {
            "id": "F3",
            "file": "F3_perception_gap.png",
            "url": "/static/figures/F3_perception_gap.png",
            "title": "Perception vs. Reasoning Gap",
            "takeaway": takeaways["F3"],
        },
        {
            "id": "F4",
            "file": "F4_hallucination_absent.png",
            "url": "/static/figures/F4_hallucination_absent.png",
            "title": "Hallucination Rate on ABSENT Signage",
            "takeaway": takeaways["F4"],
        },
        {
            "id": "F5",
            "file": "F5_synthetic_vs_real.png",
            "url": "/static/figures/F5_synthetic_vs_real.png",
            "title": "Synthetic vs. Real-Photo Transfer",
            "takeaway": takeaways["F5"],
        },
        {
            "id": "F6",
            "file": "F6_pair_consistency.png",
            "url": "/static/figures/F6_pair_consistency.png",
            "title": "Minimal-Pair Consistency Matrix",
            "takeaway": takeaways["F6"],
        },
    ]

    overall_df = compute_overall_metrics(df)
    gap_df = compute_perception_gap(df)
    halluc_df = compute_hallucination_rate(df)
    pair_df = compute_pair_consistency(df)

    model_metrics: list[dict[str, Any]] = []
    for _, row in overall_df.iterrows():
        raw_id = str(row["model_id"])
        display = _DISPLAY_MODEL_NAMES.get(raw_id, raw_id)
        model_metrics.append(
            {
                "model": display,
                "model_id": raw_id,
                "mode": str(row["mode"]),
                "tasks": int(row["total"]),
                "correct": int(row["correct"]),
                "acc": round(float(row["accuracy"]) * 100.0, 1),
                "ci": f"[{float(row['wilson_low']):.1%}, {float(row['wilson_high']):.1%}]",
            }
        )

    perception_gap_map: dict[str, dict[str, float]] = {}
    for _, row in gap_df.iterrows():
        img_acc = float(row["image_acc"]) * 100.0 if row["image_acc"] == row["image_acc"] else 0.0
        txt_acc = float(row["text_acc"]) * 100.0 if row["text_acc"] == row["text_acc"] else 0.0
        gap_pp = (
            float(row["perception_gap"]) * 100.0
            if row["perception_gap"] == row["perception_gap"]
            else 0.0
        )
        perception_gap_map[str(row["model_id"])] = {
            "image_acc": round(img_acc, 1),
            "text_acc": round(txt_acc, 1),
            "gap_pp": round(gap_pp, 1),
        }

    eval_models = sorted(df["model_id"].astype(str).unique()) if not df.empty else []
    live_models = [m for m in eval_models if not is_baseline_model(m)]
    has_live_vlm = len(live_models) > 0

    n_synth = (
        int(df[df["task_set"] != "real"]["task_id"].nunique())
        if not df.empty and "task_set" in df.columns
        else 0
    )
    n_real = (
        int(df[df["task_set"] == "real"]["task_id"].nunique())
        if not df.empty and "task_set" in df.columns
        else 0
    )

    oracle_rows = overall_df[overall_df["model_id"].isin(["oracle", "oracle_test"])]
    oracle_total = int(oracle_rows["total"].sum()) if not oracle_rows.empty else 0
    oracle_correct = int(oracle_rows["correct"].sum()) if not oracle_rows.empty else 0
    oracle_acc = round((oracle_correct / oracle_total) * 100.0, 1) if oracle_total > 0 else 0.0

    # KPI focus: prefer live VLM metrics when available, otherwise highlight baselines accurately
    target_ids = live_models if has_live_vlm else [m for m in eval_models if m != "oracle"]

    if gap_df.empty:
        gap_pp_val = 0.0
        gap_note = "No multi-mode evaluation results recorded yet."
    else:
        sub_gap = gap_df[gap_df["model_id"].isin(live_models)] if has_live_vlm else gap_df
        idx_max = sub_gap["perception_gap"].abs().idxmax()
        top_row = sub_gap.loc[idx_max]
        gap_pp_val = round(float(top_row["perception_gap"]) * 100.0, 1)
        if has_live_vlm:
            gap_note = (
                f"{top_row['model_id']}: {float(top_row['text_acc']):.1%} text vs. "
                f"{float(top_row['image_acc']):.1%} image accuracy."
            )
        else:
            gap_note = (
                f"Baseline parity ({gap_pp_val:+.1f} pp) across offline adapters; "
                "configure VLM keys in .env to measure visual bottleneck."
            )

    img_halluc = (
        halluc_df[halluc_df["mode"] == "image"]
        if (not halluc_df.empty and "image" in halluc_df["mode"].values)
        else halluc_df
    )
    if img_halluc.empty:
        halluc_val = 0.0
        halluc_note = "No ABSENT queries evaluated yet."
    else:
        sub_h = img_halluc[img_halluc["model_id"].isin(target_ids)]
        if sub_h.empty:
            sub_h = img_halluc
        halluc_val = round(float(sub_h["hallucination_rate"].mean()) * 100.0, 1)
        halluc_note = (
            f"Mean across {len(sub_h)} non-oracle adapters on {int(sub_h['absent_count'].max())} ABSENT tasks "
            "(always_ahead: 100.0% directional hallucination)."
            if not has_live_vlm and "always_ahead" in set(sub_h["model_id"])
            else f"Directional predictions when destination is unlisted across {int(sub_h['absent_count'].max())} ABSENT queries."
        )

    img_pair = (
        pair_df[pair_df["mode"] == "image"]
        if (not pair_df.empty and "image" in pair_df["mode"].values)
        else pair_df
    )
    if img_pair.empty:
        pair_val = 0.0
        pair_note = "No counterfactual pairs evaluated yet."
    else:
        sub_p = img_pair[img_pair["model_id"].isin(target_ids)]
        if sub_p.empty:
            sub_p = img_pair
        pair_val = round(float(sub_p["pair_consistency"].mean()) * 100.0, 1)
        pair_note = (
            f"Non-oracle mean across {int(sub_p['total_pairs'].max())} counterfactual minimal pairs "
            f"(oracle sanity check: {oracle_acc:.1f}%)."
        )

    return {
        "figures": figure_definitions,
        "model_metrics": model_metrics,
        "perception_gap": perception_gap_map,
        "summary_kpis": {
            "total_trials": len(df),
            "synthetic_tasks": n_synth,
            "real_tasks": n_real,
            "evaluated_models": eval_models,
            "has_live_vlm": has_live_vlm,
            "perception_gap_pp": gap_pp_val,
            "perception_gap_note": gap_note,
            "hallucination_rate_pct": halluc_val,
            "hallucination_note": halluc_note,
            "pair_consistency_pct": pair_val,
            "pair_consistency_note": pair_note,
            "oracle_acc_pct": oracle_acc,
            "oracle_note": f"Graph-grounded oracle passes {oracle_correct}/{oracle_total} synthetic + real trials.",
        },
    }


# -----------------------------------------------------------------------------
# Endpoints: Failure Gallery & Real-World Consequences
# -----------------------------------------------------------------------------
@app.get("/api/failures")
def get_failure_gallery() -> list[dict[str, Any]]:
    """Return representative model/baseline failure cases directly from reports/results.jsonl."""
    consequences: dict[str, Any] = {}
    if CONSEQUENCES_FILE.exists():
        try:
            raw_c = yaml.safe_load(CONSEQUENCES_FILE.read_text(encoding="utf-8")) or {}
            consequences = raw_c.get("consequences", {}) if isinstance(raw_c, dict) else {}
        except (OSError, yaml.YAMLError) as exc:
            logger.debug("Failed parsing consequences.yaml: %s", exc)

    df = _load_results_df()
    synth_tasks = FULL_TASKS_FILE if FULL_TASKS_FILE.exists() else SAMPLE_TASKS_FILE
    tasks_map = load_tasks_map(synth_tasks, REAL_TASKS_FILE)
    cases = select_curated_failures(
        df=df,
        tasks_map=tasks_map,
        consequences_map=consequences,
        max_cases=6,
    )

    for case in cases:
        case["image_url"] = _resolve_path_to_image_url(case.pop("image_path", ""))

    return cases


@app.get("/api/health")
def health_check():
    """Server health probe."""
    return {"status": "ok", "version": "1.0.0"}


# Mount compiled React frontend if built
frontend_dist = REPO_ROOT / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
