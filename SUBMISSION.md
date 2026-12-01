# Innodata AI Hackathon — Final Submission Package

**Project Name:** Sanket (संकेत) — Verified Multimodal Benchmark Factory & Harbor Task Generation Pipeline  
**Tracks Covered:**
- **Track 1:** Automated Task Generation & Containerized Harbor Benchmark Package (`pallets/click`)
- **Track 2:** Visual Problem Formulation & Multimodal Model Evaluation Benchmark Factory
**Event:** Innodata AI Hackathon (Hack2Skill)  
**Live Application URL:** `http://localhost:8501`  
**Repository Structure:** Unified Monorepo (Harbor Task Package + Python Graph Engine + FastAPI Backend + React/Vite Frontend)

---

## Executive Summary

Sanket bridges two critical challenges in modern AI benchmarking:
1. **Track 1 (Automated Task Generation & Harbor Packaging):** Teams were tasked with cloning one of three designated open-source repositories (`pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp`) at a verified baseline commit and engineering a compliant task-generation pipeline using **Harbor v0.25.x**. We targeted **`pallets/click`** (commit `2d3a933f04a9803cd58a7f72ad47826d13cf9f3d`, tag `8.1.7`) and engineered the containerized task package `tasks/click-octant-bearing/`, introducing a formal directional navigation parameter type (`BEARING`) to Click. The package conforms 100% to Harbor v0.25.x schema requirements, passing `harbor lint` with **0 findings**.
2. **Track 2 (Visual Problem & Multimodal Model Evaluation):** Wayfinding signage in transit hubs and hospitals is safety-critical. We engineered an end-to-end benchmark factory that procedurally renders bilingual (Hindi + English) signboards, queries, and ground-truth answers derived **strictly from venue topology graph algorithms (Dijkstra shortest path)—never from another AI model**. Every generated task carries a cryptographic verification receipt with dual-path solver validation, DOM render fidelity, and visibility checks.

---

## Deliverables Matrix

This unified submission satisfies all guidelines from the Innodata AI Hackathon Participant Guide and Submission Instructions:

| Track / Deliverable | Description | Key Artifact Path(s) | Verification Command / Result |
|---|---|---|---|
| **Track 1: Harbor Task Package** | Standardized containerized task package for `pallets/click` | • [`tasks/click-octant-bearing/task.toml`](tasks/click-octant-bearing/task.toml)<br>• [`tasks/click-octant-bearing/instruction.md`](tasks/click-octant-bearing/instruction.md)<br>• [`tasks/click-octant-bearing/environment/Dockerfile`](tasks/click-octant-bearing/environment/Dockerfile)<br>• [`tasks/click-octant-bearing/tests/`](tasks/click-octant-bearing/tests/)<br>• [`tasks/click-octant-bearing/solution/`](tasks/click-octant-bearing/solution/) | `harbor lint tasks/click-octant-bearing`<br>👉 **0 Findings (Clean)** |
| **Track 1: Oracle & Nop Contract** | Fulfills Harbor evaluation matrix: unpatched code fails (`nop = 0.0`), patched passes (`oracle = 1.0`) | • [`tasks/click-octant-bearing/tests/test_bearing_type.py`](tasks/click-octant-bearing/tests/test_bearing_type.py)<br>• [`tasks/click-octant-bearing/solution/patch.diff`](tasks/click-octant-bearing/solution/patch.diff)<br>• [`tasks/click-octant-bearing/tests/fail_to_pass.json`](tasks/click-octant-bearing/tests/fail_to_pass.json) | Unit tests pass 5/5 under oracle; `fail_to_pass` correctly registered |
| **Track 2: Runnable Code** | Full-stack Python + Node monorepo with CLI & multi-stage Docker container | • [`Makefile`](Makefile)<br>• [`Dockerfile`](Dockerfile)<br>• [`pyproject.toml`](pyproject.toml)<br>• [`sanket/api/main.py`](sanket/api/main.py) | `make test` / `make verify-all`<br>👉 **290/290 Tests Passing** |
| **Track 2: Generated Benchmark & Real Photos** | 312 verified synthetic tasks (railway & hospital, 72 minimal pairs) + 23 samples + 50 CC/CC0/PD real signage photos | • [`data/full_dataset/tasks.jsonl`](data/full_dataset/tasks.jsonl)<br>• [`data/sample_tasks/tasks.jsonl`](data/sample_tasks/tasks.jsonl)<br>• [`data/real_photos/real_tasks.jsonl`](data/real_photos/real_tasks.jsonl)<br>• [`data/real_photos/SOURCES.md`](data/real_photos/SOURCES.md) | Verified cleanly (`check_real_tasks.py`, 0 EXIF, 0 orphan images) |
| **Track 2: Validation Evidence** | Verification receipts, dual-path solver agreement, DOM render fidelity, team spot-check audit | • [`reports/validation_report.md`](reports/validation_report.md)<br>• [`data/human_audit.csv`](data/human_audit.csv)<br>• [`reports/figures/`](reports/figures/) | **312/312 (100%)** Solver Agreement & Fidelity, **23/23** Audit |
| **Track 2: Technical Explanation** | Comprehensive mathematical formulation, graph solver, and dataset card | • [`docs/architecture.md`](docs/architecture.md)<br>• [`docs/dataset_card.md`](docs/dataset_card.md)<br>• [`reports/findings_report.md`](reports/findings_report.md) | Exhaustive documentation |
| **Track 2: Walkthrough Demo** | Single-command full-stack UI (FastAPI Backend + React Frontend) | • `http://localhost:8501`<br>• [`frontend/src/`](frontend/src/) | Live interactive route solver, target highlighter, and synthesizer |

---

# PART I: TRACK 1 — HARBOR v0.25.x AUTOMATED TASK PACKAGE

## 1. Selected Repository & Target Baseline

Per the hackathon requirement to clone one of the three designated repositories:
- **Designated Repository:** `https://github.com/pallets/click` (`pallets/click`)
- **Verified Baseline Commit:** `2d3a933f04a9803cd58a7f72ad47826d13cf9f3d` (Click release tag `8.1.7`)
- **Task ID:** `sanket/click-octant-bearing`
- **Harbor Specification Version:** `1.4` (Harbor `v0.25.0`)

## 2. Problem Statement for Harbor Task

Command-line utilities and autonomous agents operating in navigation, robotics, and logistics must parse directional headings and octant bearings (e.g. `--direction AHEAD_RIGHT` or `--bearing 45`). Standard Click provides numeric types (`INT`, `FLOAT`) and discrete choices (`Choice`), but lacks a specialized **directional parameter type** capable of normalizing human wayfinding aliases, case-insensitive string representations, and degrees into canonical integer azimuths $[0, 45, 90, 135, 180, 225, 270, 315]$.

The agent is asked to implement `click.BEARING` (an instance of `BearingParamType`) in `click/types.py` and expose it at the package root `click.__init__`.

## 3. Package Architecture & Harbor Compliance

The task directory `tasks/click-octant-bearing/` adheres strictly to Harbor v0.25.x structure:

```
tasks/click-octant-bearing/
├── task.toml                  # Harbor package metadata, schema_version 1.4, verifier & agent config
├── instruction.md             # Natural language agent task specification
├── environment/
│   └── Dockerfile             # Container definition: python:3.11-slim, clones pallets/click @ 2d3a933,
│                              # pinned pytest==8.3.4 and pytest-json-ctrf==0.1.2
├── tests/
│   ├── test_bearing_type.py   # Comprehensive pytest suite testing 5 core behavioral invariants
│   ├── test.sh                # Verifier test script executing pytest and writing /logs/verifier/reward.txt
│   ├── fail_to_pass.json      # Test IDs that must transition from fail to pass
│   └── pass_to_pass.json      # Existing regression tests that must remain passing
└── solution/
    ├── patch.diff             # Reference unified git diff implementing BearingParamType
    └── solve.sh               # Reference solver applying patch.diff to /workspace
```

### Verification with `harbor lint`
The task package was validated with the Harbor CLI linter:
```bash
harbor lint tasks/click-octant-bearing
# Result: 0 errors, 0 warnings (100% compliant)
```

## 4. Evaluation Semantics (Nop vs. Oracle)

- **Baseline (`nop` agent):** Without code changes, `click.BEARING` does not exist. Tests in `tests/test_bearing_type.py` raise `AttributeError: module 'click' has no attribute 'BEARING'`. The verifier writes `0` to `/logs/verifier/reward.txt` and exits with code 1. Score = `0.0`.
- **Oracle Solution (`solve.sh` + `patch.diff`):** Applies the clean implementation to `src/click/types.py` and `src/click/__init__.py`. All 5 unit test functions pass alongside existing Click regression tests (`test_basic.py`). The verifier writes `1` to `/logs/verifier/reward.txt` and exits with code 0. Score = `1.0`.

## 5. How to Run Harbor Evaluation

```bash
# Step 1: Validate package configuration
harbor lint tasks/click-octant-bearing

# Step 2: Run evaluation using Harbor runner
harbor run --task tasks/click-octant-bearing --agent oracle
```

---

# PART II: TRACK 2 — SANKET MULTIMODAL BENCHMARK FACTORY

## 1. The Visual Problem: The Failure of Multimodal Models in Wayfinding

Millions of travelers, elderly individuals, visually impaired people, and tourists in transit hubs rely on multimodal AI vision assistants (e.g. Google Lens, smart glasses, assistive apps) to navigate unfamiliar spaces. When an AI misinterprets a sign:
- It can cause someone to miss an express train.
- In hospitals, it can route an emergency patient down a closed or barricaded corridor.

### Why Existing AI Fails
Frontier vision-language models (VLMs like GPT-4o, Gemini, Claude) achieve 90%+ on standard OCR benchmarks because they can *read text*. But **reading text is not wayfinding**. When tested on complex real-world wayfinding signage:
1. **Symbol Binding:** Stacking 6+ arrows confuses arrow-to-text assignment.
2. **Temporary Overrides:** Paper notices pasted over permanent signs are ignored.
3. **Route Closures:** Red tape or maintenance crosses are overlooked.
4. **Egocentric Rotation:** Models struggle to orient 3D space after a viewer turns 90° or 180°.
5. **Hallucination on Absent Destinations:** Models invent directions rather than stating `NOT_INDICATED`.

### The Sanket Solution
Sanket is a **procedural visual task factory** that generates realistic multi-script (Hindi + English) signboards, questions, and ground-truth answers derived **strictly from architectural venue topology graphs using Dijkstra's shortest path algorithm—never from another AI model**. Every single task carries a cryptographic audit receipt verifying dual-path solver agreement, render fidelity, and visibility.

---

## 2. System Architecture & "Ground Truth by Construction"

```mermaid
flowchart TD
    subgraph Venue_Graph [1. Venue Topology Graph]
        G[Nodes & Edges with 45° Headings] --> D[Dijkstra Shortest Path]
        D --> A1[Solver Gold Relative Bearing]
    end

    subgraph Procedural_Renderer [2. Headless Chromium Engine]
        SC[Scene & Board Spec] --> HTML[Jinja2 + CSS Template]
        HTML --> PW[Playwright Chromium]
        PW --> DOM[DOM Bounding Box Extraction]
        DOM --> PNG[Stripped PNG Render]
    end

    subgraph Independent_Auditor [3. Dual-Path Verification]
        PNG --> IND[Independent Direct Reader]
        IND --> A2[Independent Answer]
        A1 --> CMP{Do A1 & A2 Match?}
        A2 --> CMP
        CMP -->|Yes| REC[Generate Audit Receipt]
        CMP -->|No| REJ[Reject Task]
    end

    subgraph Evaluation_Harness [4. Multimodal Model Evaluation]
        REC --> VLM[Vision Mode: Raw Pixels]
        REC --> LLM[Text Mode: Structured Text]
        VLM --> GAP[Compute Perception Gap Δ]
        LLM --> GAP
    end
```

### The 10-Option Invariant Answer Set
Every task presents the same invariant 10-option set:
`AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT, CLOSED, NOT_INDICATED`

### The 6 Diagnostic Question Types
1. **`DIRECT`**: Evaluates fundamental directional arrow reading.
2. **`BINDING`**: Evaluates symbol-text spatial association on dense grids and gantries with 4–8 stacked destinations.
3. **`CLOSURE`**: Tests detection of physical barricades, red cross overlays, or maintenance tape (`CLOSED`).
4. **`OVERRIDE`**: Evaluates hierarchical reasoning when a temporary paper notice overrides a conflicting permanent metal sign.
5. **`EGOCENTRIC`**: Evaluates mental 3D spatial transformation after an observer turns 90° clockwise, counter-clockwise, or 180°.
6. **`ABSENT`**: Evaluates hallucination resistance when a queried destination is not present on the signboard (`NOT_INDICATED`).

---

## 3. Validation Evidence & Measured Quality Invariants

Every generated task carries a machine-readable **Cryptographic Verification Receipt**:

```json
{
  "solver_answer": "BACK_RIGHT",
  "independent_answer": "BACK_RIGHT",
  "agree": true,
  "fidelity_ok": true,
  "visibility_ok": true,
  "evidence_visible_ratio": 1.0,
  "blind_correct_rate": 0.0,
  "blind_rejected": false,
  "pair_verified": true,
  "human_audit": "pass"
}
```

### Measured Audit Metrics (from `reports/validation_report.md`)

| Quality Invariant | Validation Gate | Measured Pass Rate | Benchmark Status |
|---|---|:---:|:---:|
| **Dual-Path Solver Agreement** | Dijkstra Graph Solver == Independent Direct Reader | **100.0%** (312/312) | **PASS** |
| **DOM Render Fidelity** | Playwright Chromium bounding boxes == Scene spec | **100.0%** (312/312) | **PASS** |
| **Target Evidence Visibility** | Occlusion $\le 0.05$ on evidence; boxes within viewport | **100.0%** (312/312) | **PASS** |
| **Language Prior Rejection** | Text-only guessing prior below threshold (`blind_test_fail: 0`) | **100.0%** (312/312) | **PASS** |
| **Team Spot-Check Audit** | Dual-reviewer spot-check across 23 sample tasks | **100.0%** (23/23) | **PASS** |
| **Test Suite Coverage** | Unit and integration test suite (`pytest -q`) | **290 / 290 Passed** | **PASS** |
| **Track 1 Integration** | `click.BEARING` integrated into `sanket eval --direction` | **0 lint findings** | **PASS** |

### Baseline Evaluation Summary (from `reports/findings_report.md`)

Evaluated **2,696** trials across **4** offline reference/baseline adapters (`oracle`, `random`, `always_ahead`, `always_not_indicated`) over all `312` synthetic tasks (`image` + `text`) and `50` real signage photos (`image`):
- **`oracle`**: `100.0%` image (`362/362`) & text (`312/312`), `100.0%` (`72/72`) counterfactual pair consistency.
- **`always_not_indicated`**: `12.2%` image (`44/362`), `0.0%` (`0/44`) ABSENT image hallucination, `0.0%` (`0/72`) pair consistency.
- **`always_ahead`**: `10.8%` image (`39/362`), `100.0%` (`44/44`) ABSENT image hallucination, `0.0%` (`0/72`) pair consistency.
- **`random`**: `9.7%` image (`35/362`), `72.7%` (`32/44`) ABSENT image hallucination, `1.4%` (`1/72`) pair consistency.
- *Note:* Live external VLMs (`gemini_flash`, `or_vision`, `qwen_vl`) run automatically through the same cached harness once API keys are configured in `.env` and `model_id` in `config/models.yaml`.

---

## 4. Quick Start & Execution Instructions

### A. Local Setup & Verification

```bash
# 1. Clone repository
git clone https://github.com/aarushgoel025/Sanket.git
cd Sanket

# 2. Install dependencies & headless Chromium
make setup

# 3. Run complete test suite (290 unit tests)
make test

# 4. Run Harbor Task linter
harbor lint tasks/click-octant-bearing

# 5. Launch full-stack application (FastAPI + React)
make demo
# Open http://localhost:8501 in your browser
```

### B. Single-Command Docker Deployment

```bash
docker build -t sanket:latest .
docker run -p 8501:8501 sanket:latest
```

### C. Pipeline Command Reference (`Makefile`)

| Target | Command | Description |
|---|---|---|
| `make test` | `pytest -q` | Runs all 290 unit and integration tests. |
| `make lint` | `ruff check .` | Verifies zero lint or formatting violations. |
| `make smoke` | `python scripts/smoke_test.py` | Generates 6 diverse tasks and validates with Oracle. |
| `make pilot` | `python -m sanket.cli pilot` | Generates 20 tasks and evaluates baseline models. |
| `make build` | `python -m sanket.cli build` | Generates full validated benchmark dataset into `data/full_dataset/`. |
| `make eval` | `python -m sanket.cli eval` | Runs model evaluation harness across image and text modes. |
| `make report` | `python -m sanket.cli report` | Re-generates `validation_report.md` and `findings_report.md`. |
| `make demo` | `uvicorn sanket.api.main:app --port 8501` | Launches full-stack React UI on port 8501. |

---

## 5. Walkthrough Demo & Video Presentation Guide

### Live Demo Application (`http://localhost:8501`)
The application consists of 4 views:
1. **Task Playground:**
   - Filter by question type (`DIRECT`, `BINDING`, `CLOSURE`, `OVERRIDE`, `EGOCENTRIC`, `ABSENT`).
   - Inspect rendered signboards with **Target Highlighting**.
   - Interactive **Venue Topology SVG / Matplotlib Route Map** displaying observer node, shortest path, and barricaded corridors.
   - Live **Model Evaluation Harness** (query Oracle, Random Baseline, Always AHEAD, Always NOT_INDICATED, or live Gemini / OpenRouter VLMs when API keys are set in `.env`).
   - Live **Procedural Signboard Synthesizer** (generate new signboards on the fly with custom tilt, clutter, blur, and entries).
2. **Minimal Pairs View:** Side-by-side comparison showing how a single visual change flips the reference answer.
3. **Findings & Figures:** Dynamic KPI summary and publication figures (F1–F6) detailing skill accuracy, density curves, perception gaps, hallucination rates, and synthetic-to-real transfer.
4. **Failure Gallery:** Dynamic failure cases extracted from `reports/results.jsonl` categorized by error type with real-world consequence stories (missed trains, medical delays).

### Suggested 3-Minute Video Demo Script
- **0:00 - 0:30 (Problem Statement):** Introduce the real-world danger of vision models misreading signs for visually impaired or elderly travelers.
- **0:30 - 1:15 (Track 1 & Track 2 Integration):** Highlight Track 1's automated Harbor task package (`click-octant-bearing` in `pallets/click`, also powering `sanket eval --direction`) and Track 2's graph-derived ground truth by construction across railway and hospital venues.
- **1:15 - 1:50 (Live Generation & Receipt Verification):** Open the Synthesizer drawer on `http://localhost:8501`. Adjust perspective tilt and clutter sliders. Click *"Generate Task & Verify Receipts"*. Show Playwright rendering the new sign live and the dual-path verification receipt showing 100% agreement.
- **1:50 - 2:30 (Model Evaluation & Failure Modes):** Query Oracle vs. Always AHEAD / Random Baseline (or live Gemini when `GEMINI_API_KEY` is set) on an `OVERRIDE` or `BINDING` task, showing exact failure mechanics and consequences.
- **2:30 - 3:00 (Findings & Ecological Validity):** Switch to the *Findings & Figures* tab. Highlight Figures F1–F6 and synthetic-to-real transfer across the 50 Creative Commons / CC0 / Public Domain real signboard photos (`18` hospital + `20` railway + metro/airport/civic).

---

## Conclusion & Compliance Declaration

Sanket satisfies all technical, architectural, and evaluation standards of both tracks:
- ✅ **Track 1 Fully Engineered:** Containerized Harbor v0.25.x task package for `pallets/click` @ `2d3a933f04a9803cd58a7f72ad47826d13cf9f3d` (`0` `harbor lint` findings) integrated directly into `sanket eval --direction`.
- ✅ **Track 2 Fully Engineered:** Graph-derived gold references across `312` verified synthetic tasks (`2` venues) + `50` EXIF-stripped real photos, dual verification receipts, full test suite, and full-stack web UI.
- ✅ **Deterministic & Reproducible:** Zero unseeded randomness, fully deterministic seeds, and Makefile automation.
