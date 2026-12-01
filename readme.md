# Sanket: Visual Task Factory for Wayfinding Benchmark

> [!IMPORTANT]
> **Innodata AI Hackathon Submission — Track 2: Visual Task Factory**  
> Complete evaluation artifacts, deliverables matrix, and execution guides are documented in **[`SUBMISSION.md`](SUBMISSION.md)**:
> - **Track 2 (Visual Task Factory & Multimodal Model Evaluation):** Ground truth by construction across `312` verified synthetic tasks (`240` base + `72` counterfactual minimal-pair variants) + `50` real-world signage photographs (`R001`–`R050`), `6` diagnostic question categories, verification receipts, and live interactive FastAPI + React web app (`make demo` on `http://localhost:8501`).
> - **Companion Harbor Task Package (`tasks/click-octant-bearing/`):** One pinned Harbor v0.25.x task package for `pallets/click` @ `2d3a933f04a9803cd58a7f72ad47826d13cf9f3d` (passes `harbor lint` cleanly). Note: this is a single companion CLI task illustrating an octant-bearing parameter type rather than a multi-task Track 1 automated factory.

**A verified multimodal benchmark factory for wayfinding and directional signage.**  
*(Sanket / संकेत is the Hindi word for "sign", "signal", or "indicator".)*

Sanket generates procedural signboard images (railway stations, hospitals, metro, airports), contextual wayfinding questions, and ground-truth reference answers derived deterministically from venue layout graphs—**never from a model**. It then evaluates multimodal language models (VLMs) on those tasks, isolates perception failures from reasoning failures, and reports exact failure modes with mathematical receipts.

---

## Key Differentiators

1. **Ground Truth by Construction**: Gold answers originate strictly from graph shortest-path algorithms ([sanket/graph/solver.py](sanket/graph/solver.py)) and orientation geometry ([sanket/graph/orientation.py](sanket/graph/orientation.py)), verified by an independent direct-reading verifier ([sanket/verify/independent.py](sanket/verify/independent.py)).
2. **Machine-Readable Verification Receipt**: Every task includes an audit receipt asserting dual-path agreement, DOM render fidelity, target visibility, and zero-image guessing prior rejection.
3. **Visual Necessity (Blind Test)**: Tasks answerable without the image (language model prior leakage) are rejected.
4. **Counterfactual Minimal Pairs**: A single minimal visual alteration (e.g. rotating one arrow 45°, removing a notice) flips the reference answer to test whether models truly look.
5. **Perception vs. Reasoning Split**: Comparing raw pixel image mode against structured text mode directly isolates the **perception gap**.
6. **Real-Photo Ecological Transfer**: Hand-labelled, EXIF-stripped public station photographs evaluate transfer from synthetic benchmarks to real-world signage.

---

## Quickstart

Follow these steps on a clean machine to go from checkout to running the interactive demo in under 15 minutes:

### 1. Clone & Setup

```bash
git clone https://github.com/aarushgoel025/Sanket.git sanket
cd sanket

# Copy environment configuration
cp .env.example .env

# Install Python requirements and Playwright headless Chromium
make setup
```

### 2. Verify Installation

```bash
# Run the complete test suite
make test

# Run the 6-task end-to-end smoke test
make smoke

# Run all verification checks (lint, tests, smoke test)
make verify-all
```

### 3. Pipeline Workflow

```bash
# Smoke test + 20-task pilot evaluation
make pilot

# Build procedural benchmark dataset (data/full_dataset)
make build

# Evaluate configured models in image and text modes (cached, resumable)
make eval

# Optional: slice evaluation by octant bearing (uses Click BEARING parameter type)
python -m sanket.cli eval --direction AHEAD_RIGHT

# Evaluate real-world signboard photo benchmark
make eval-real

# Generate validation and findings markdown reports and publication figures F1-F6
make report

# Launch the primary React + FastAPI web application on http://localhost:8501
make demo

# Optional: launch legacy offline Streamlit viewer (`demo/app.py`)
make demo-streamlit
```

---

## Docker Deployment

The repository includes a [`Dockerfile`](Dockerfile) configured with `python:3.11-slim`, Playwright headless Chromium, Node 20 for building the React UI, and local open fonts. **Setup Note:** `requirements.txt` currently pins `numpy==2.5.4` (which requires Python `>=3.12`), and `pyproject.toml` omits `fastapi`/`uvicorn`; for local execution, use Python `>=3.12` with `pip install -r requirements.txt` rather than `pip install -e .` alone (see [Current Status & Known Limitations](#current-status--known-limitations)):

```bash
# Build Docker image
docker build -t sanket .

# Run demo container (serves FastAPI + React UI on port 8501)
docker run -p 8501:8501 sanket
```

Open `http://localhost:8501` in your browser.

---

## Question Types & Answer Contract

Every task presents a question and the **same fixed 10 canonical options in invariant order**:
```
AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT, CLOSED, NOT_INDICATED
```

| Question Type | Wayfinding Capability Tested |
|---|---|
| **DIRECT** | Reading the primary directional arrow for a single destination. |
| **BINDING** | Correctly associating stacked or grouped arrows with their respective destination text. |
| **CLOSURE** | Recognizing route closures, maintenance overlays, or crossed-out entries (`CLOSED`). |
| **OVERRIDE** | Recognizing temporary notices that supersede conflicting permanent signage. |
| **EGOCENTRIC** | Mentally rotating heading following an observer turn (e.g., turn 90° clockwise). |
| **ABSENT** | Correctly identifying when a destination is not shown on the signboard (`NOT_INDICATED`). |

---

## Benchmark Task Format

Each line of `data/sample_tasks/tasks.jsonl` or `data/full_dataset/tasks.jsonl` is a self-contained JSON object:

```json
{
  "task_id": "task_0000",
  "schema_version": "1.0.0",
  "generator_version": "1.0.0",
  "seed": 3393549140,
  "qtype": "DIRECT",
  "question": "You are standing in front of this signboard. Which way should you go to reach Platform 6?",
  "options": [
    "AHEAD", "AHEAD_RIGHT", "RIGHT", "BACK_RIGHT", "BACK",
    "BACK_LEFT", "LEFT", "AHEAD_LEFT", "CLOSED", "NOT_INDICATED"
  ],
  "gold": "BACK_RIGHT",
  "image_path": "data/sample_tasks/images/task_0000.png",
  "scene_path": "data/sample_tasks/scenes/task_0000.json",
  "target_dest_id": "d_p6",
  "turn_cw": null,
  "skill_tags": ["arrow_reading", "multi_script"],
  "difficulty": {
    "n_entries": 5,
    "perspective_deg": 8.72,
    "blur": 0.63,
    "noise": 0.0075,
    "lighting": 0.1,
    "clutter": 6,
    "occlusion": 0.105,
    "jpeg_quality": 92,
    "template": "board_list"
  },
  "pair_id": "pair_task_0000",
  "pair_role": "a",
  "receipt": {
    "solver_answer": "BACK_RIGHT",
    "independent_answer": "BACK_RIGHT",
    "agree": true,
    "fidelity_ok": true,
    "visibility_ok": true,
    "evidence_visible_ratio": 1.0,
    "blind_correct_rate": 0.0,
    "blind_rejected": false,
    "pair_verified": true,
    "human_audit": "unaudited",
    "notes": ""
  }
}
```

### Real Signboard Task Format

Hand-labelled real photo tasks located in `data/real_photos/real_tasks.jsonl`:

```json
{
  "task_id": "R001",
  "image_path": "images/R001.jpg",
  "question": "You are looking at this metro station signboard. Which way should you go to reach Exit B?",
  "options": ["AHEAD", "AHEAD_RIGHT", "RIGHT", "BACK_RIGHT", "BACK", "BACK_LEFT", "LEFT", "AHEAD_LEFT", "CLOSED", "NOT_INDICATED"],
  "gold": "LEFT",
  "notes": "hand-labelled CC BY-SA 4.0 real photo; verified by independent visual inspection (Exit B left arrow, Exit A right arrow)"
}
```

---

## Validation Summary

Generated via `make report` from the dataset and audit artifacts (`data/full_dataset/tasks.jsonl`, `data/full_dataset/build_stats.json`, `data/human_audit.csv`, and `data/real_photos/real_tasks.jsonl`):

| Verification Gate | Required Invariant | Measured Result | Pass Rate | Status |
|---|---|:---:|:---:|:---:|
| **Dual-Path Solver Agreement** | `solver_answer == independent_answer` | 312/312 | 100.0% | **PASSED** |
| **DOM Render Fidelity** | Arrow angles & labels match DOM bounding box spec | 312/312 | 100.0% | **PASSED** |
| **Target Evidence Visibility** | `occluded_ratio` $\le 0.10$ on evidence (`evidence_visible_ratio == 1.0`); within viewport | 312/312 | 100.0% | **PASSED** |
| **Offline Blind-Test Filter** | Zero-image score $< 0.67$ (`FakeBlindAdapter(mode="random")`, `3` samples) on base tasks (`+72` `_b` pairs `null`) | 240/240 base (`160` @ `0.0`, `75` @ `0.3333`, `5` @ `0.6667`) | 100.0% of base | **PASSED (Offline)** |
| **Sample Spot-Check Audit** | Historical spot-check in `data/human_audit.csv` (`task_0000`–`task_0019`); `full_dataset` rows marked `unaudited` | 23/23 sample rows | — | **SAMPLE ONLY** |
| **Venue & Skill Distribution** | Orthogonal railway (`158`) + hospital (`154`) across 6 skills (`480` built: `16` duplicate, `224` quota-trimmed, `240` base + `72` pairs) | 40–80 / type | 100.0% | **PASSED** |
| **Directional Option Balance** | Canonical options $\le 25\%$ ceiling (`6.7%`–`12.8%`) | 10/10 balanced | 100.0% | **PASSED** |
| **Real Image Privacy & Cleanliness** | 50 CC0/CC/PD photos EXIF-stripped (`R001`–`R050`; verified by `scripts/check_real_tasks.py`) | 0 EXIF chunks | 100.0% | **PASSED** |

---

## Findings Summary

Empirical findings generated via `make report` from `reports/results.jsonl` (`2,696` total trials across `312` synthetic tasks × `image`/`text` + `50` real photos × `image`):

> [!NOTE]
> The committed results cover the 4 deterministic reference/baseline adapters (`oracle`, `random`, `always_ahead`, `always_not_indicated`). To benchmark live external VLMs (`gemini_flash`, `or_vision`, `qwen_vl`), configure `model_id` in `config/models.yaml`, place API credentials in `.env` (see `.env.example`), and run `make eval && make eval-real && make report`.

### Overall Adapter & Baseline Performance (`reports/findings_report.md`)

| Model / Adapter | Image Mode Accuracy | 95% Wilson CI | Text Mode Accuracy | 95% Wilson CI | ABSENT Hallucination (Image) |
|---|:---:|:---:|:---:|:---:|:---:|
| **Oracle** (Ground-Truth Reference) | **100.0%** (362/362) | [99.0%, 100.0%] | **100.0%** (312/312) | [98.8%, 100.0%] | **0.0%** (0/44) |
| **Always NOT_INDICATED** | **12.2%** (44/362) | [9.2%, 15.9%] | **12.8%** (40/312) | [9.6%, 17.0%] | **0.0%** (0/44) |
| **Always AHEAD** | **10.8%** (39/362) | [8.0%, 14.4%] | **9.6%** (30/312) | [6.8%, 13.4%] | **100.0%** (44/44) |
| **Random Baseline** | **9.7%** (35/362) | [7.0%, 13.2%] | **10.6%** (33/312) | [7.6%, 14.5%] | **72.7%** (32/44) |

### Key Takeaways From Verified Runs

1. **Graph Reference Verification (`100.0%`)**: `oracle` achieves `362/362` exact match across all `312` synthetic tasks (`image` + `text`) and `50` real-world signboard photos, plus `72/72` (`100.0%`) minimal-pair consistency, confirming end-to-end parser, scorer, and reference integrity.
2. **Hard Baselines Confirm No Majority-Class Shortcut**: Always guessing `AHEAD` achieves `10.8%` (`39/362`) and guessing uniformly at random achieves `9.7%` (`35/362`), matching theoretical chance across the 10-option contract and scoring `0.0%` (`0/72`) / `1.4%` (`1/72`) on counterfactual pairs.
3. **Abstention vs. Directional Hallucination Trade-Off**: `always_ahead` hallucinates an active direction on `100.0%` (`44/44`) of image-mode `ABSENT` queries (`40` synthetic `ABSENT` + `4` real `NOT_INDICATED`; `0.0%` on `CLOSURE`), while `always_not_indicated` achieves `0.0%` hallucination at `0.0%` accuracy on directional and closure tasks.
4. **Baseline Pipeline Parity (`-1.3%` Mean Gap) — Live VLM Runs Pending Keys**: Across the 4 deterministic reference/baseline adapters currently committed in `reports/results.jsonl` (`2,696` total cached trials: `1,248` synthetic image trials at `33.3%` vs. `200` real image trials at `32.0%`), the real-photo suite mirrors synthetic option balance and baseline parity. Live multimodal VLMs are supported via adapter configuration in `config/models.yaml` and `.env`, but are not yet included in the committed baseline results artifact.

### Current Status & Known Limitations

- **Deterministic Baselines vs. Live Frontier VLMs:** Committed benchmark results (`reports/results.jsonl`, `2,696` rows) cover `oracle`, `always_ahead`, `always_not_indicated`, and `random` to verify task integrity and scorer/parser parity. Running live VLMs requires adding provider credentials in `.env` and model IDs in `config/models.yaml`.
- **Offline Blind Filtering & Unaudited Full Build:** `data/full_dataset/tasks.jsonl` (`312` rows) was built offline with `FakeBlindAdapter(mode="random")` (`blind_samples=3`, `blind_threshold=0.67`; `72` counterfactual `_b` partners retain `blind_correct_rate: null`) and carries `human_audit: "unaudited"`. `data/human_audit.csv` (`23` rows) covers an earlier sample batch (`task_0000`–`task_0019`).
- **Environment & Packaging Caveats:** `requirements.txt` pins `numpy==2.5.4` (which requires Python `>=3.12`), whereas `Dockerfile` currently references `python:3.11-slim`. Additionally, `pyproject.toml` omits `fastapi` and `uvicorn`, so local installs should use Python `>=3.12` with `pip install -r requirements.txt`.
- **Synthetic Domain Scope & Secondary Paths:** Generated scenes model single-board planar signage layouts across `railway_station` and `hospital` graphs; `regional` non-Latin script rendering remains a schema placeholder, and `CLOSURE`/`ABSENT` rely on distinct question phrasings. The primary interactive UI is the React + FastAPI app (`frontend/` + `sanket/api/main.py`), alongside a secondary/legacy `demo/app.py`.
- **Harbor Task Clarification:** `tasks/click-octant-bearing/` is a single companion Harbor v0.25.x packaged CLI task (`pallets/click`), included alongside this Track 2 repository rather than claiming a multi-task Track 1 automated factory.

---

## Publication Figures

The reporting pipeline produces publication-quality charts saved to `reports/figures/`:

| Figure | Chart Type | Finding / Message |
|---|---|---|
| **F1** | Model $\times$ Skill Heatmap | Granular accuracy breakdown across wayfinding skills. |
| **F2** | Accuracy vs. Difficulty Line Chart | Impact of perspective warp, clutter, blur, and occlusion on accuracy. |
| **F3** | Image vs. Text Mode Grouped Bar | The **perception gap** (text reasoning accuracy minus image accuracy). |
| **F4** | Hallucination Rate on ABSENT Tasks | Tendency of models to assert a direction when destinations are missing. |
| **F5** | Synthetic vs. Real Transfer Scatter | Ecological validity: correlation between synthetic and real photo accuracy with 95% Wilson intervals. |
| **F6** | Minimal-Pair Consistency Graphic | Sensitivity of predictions under single visual counterfactual edits. |

---

## How to Add a New Model

1. **Configure Model**: Add a profile to `config/models.yaml`:
   ```yaml
   models:
     - name: my_vlm
       adapter: gemini       # Or openai_compat, hf_qwen, oracle, random
       model_id: my-vlm-model-id
       rpm: 10
       enabled: true
   ```
2. **Set API Credentials**: Add the corresponding API key to `.env`:
   ```bash
   GEMINI_API_KEY="your-api-key"
   # or OPENROUTER_API_KEY="your-key"
   ```
3. **Add Custom Adapter (Optional)**: If targeting a custom API provider, create `sanket/evaluate/adapters/my_adapter.py` subclassing `BaseAdapter`:
   ```python
   from sanket.evaluate.adapters.base import BaseAdapter
   from sanket.schema import RawResponse, Task


   class MyAdapter(BaseAdapter):
       def answer(self, task: Task, mode: str = "image", prompt_version: str = "v1") -> RawResponse:
           # Query provider API and return RawResponse
           ...
   ```
4. **Run Evaluation**:
   ```bash
   python -m sanket.cli eval --models my_vlm
   ```
5. **View Results**: Regenerate reports (`make report`) or inspect interactively in the web app (`make demo`).

---

## Repository Tree

```
sanket/
├── assets/
│   ├── fonts/               # Open-licence Noto Sans & Devanagari TTF fonts
│   ├── icons/               # Custom wayfinding SVG pictograms
│   └── templates/           # Jinja2 HTML templates for signboards (list, grid, gantry)
├── config/
│   ├── venues/              # Venue layout graphs (railway, hospital)
│   ├── default.yaml         # Generation quotas, thresholds, knobs
│   ├── models.yaml          # Evaluation models and rate limits
│   └── consequences.yaml    # Qualitative real-world failure consequences
├── data/
│   ├── full_dataset/        # Generated benchmark dataset
│   ├── sample_tasks/        # Committed sample benchmark tasks with receipts
│   ├── real_photos/         # Hand-labelled real signboard photos (EXIF stripped)
│   └── cache/               # SQLite evaluation response cache (gitignored)
├── demo/
│   ├── app.py               # Secondary offline Streamlit viewer
│   └── pages/               # Streamlit multi-page findings & minimal pairs
├── frontend/                # Primary React + TypeScript + Tailwind interactive web UI
├── reports/
│   ├── validation_report.md # Dataset integrity and receipt verification report
│   ├── findings_report.md   # Model benchmark findings and failure gallery
│   └── figures/             # Output PNG charts (F1 to F6)
├── sanket/
│   ├── analysis/            # Metrics, heatmaps, failure gallery, report compiler
│   ├── api/                 # FastAPI backend server serving UI & endpoints
│   ├── evaluate/            # Resumable runner, parser, scorer, prompts, adapters
│   ├── generator/           # Scene builder, Jinja2/Playwright renderer, augmentations
│   ├── graph/               # Orientation and graph shortest-path solver (human-owned)
│   ├── pipeline/            # Build pipeline, deduplication, minimal pairs
│   ├── questions/           # Question templates, option contracts, & BEARING param type
│   ├── cli.py               # Typer CLI (build, eval --direction, pilot, report)
│   └── schema.py            # Pydantic data models (single source of truth)
├── scripts/
│   ├── smoke_test.py        # 6-task end-to-end smoke test
│   ├── run_pilot.sh         # Shell script orchestrating pilot pipeline
│   ├── strip_exif.py        # EXIF removal script for real photos
│   └── check_real_tasks.py  # Integrity verifier for real tasks
├── tasks/
│   └── click-octant-bearing/ # Companion Harbor v0.25.x task package (pallets/click)
├── tests/                   # Pytest test suite
├── Dockerfile               # Container definition (targets python:3.11-slim; see setup caveats)
├── Makefile                 # Standard project targets
├── RELEASE_NOTES.md         # Release notes
├── SUBMISSION.md            # Hackathon submission deliverables matrix & guides
└── readme.md                # Project documentation
```

---

## Ethics & Compliance

- **No Personal Data**: Real photos contain public signage only; no faces, people, or private credentials.
- **Privacy Enforcement**: All images have EXIF metadata completely stripped.
- **Fictional Issuers**: Procedural venues, station names, and signage issuers are fictional; generated images carry a discrete `"SYNTHETIC"` watermark.
- **Licenses**: Code is released under the MIT License. Fonts are licensed under the SIL Open Font License (OFL).
