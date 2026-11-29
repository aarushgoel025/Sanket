# Innodata AI Hackathon — Track 2 Final Submission Package

**Project Name:** Sanket (संकेत) — Verified Multimodal Benchmark Factory for Wayfinding Signage  
**Track:** Track 2 — Visual Problem & Model Evaluation  
**Event:** Innodata AI Hackathon (Hack2Skill)  
**Live Application URL:** `http://localhost:8501`  
**Repository Structure:** Unified Monorepo (Python Graph Engine + FastAPI Backend + React/Vite Frontend)

---

## Executive Summary & Visual Problem Statement

### The Problem
Millions of travelers, elderly individuals, visually impaired people, and tourists in transit hubs (railway stations, metro interchanges, hospitals) rely on multimodal AI vision assistants (e.g. Google Lens, smart glasses, assistive apps) to navigate unfamiliar spaces. When an AI misinterprets a sign:
- It can cause someone to miss an express train (reading an arrow towards the wrong platform).
- Worse, in hospitals, it can route an emergency patient down a closed or barricaded wing.

### The Benchmark Failure of Existing AI
Frontier vision-language models (VLMs like GPT-4o, Gemini, Claude) achieve 90%+ on standard OCR benchmarks because they can *read text*. But **reading text is not wayfinding**. When tested on complex real-world wayfinding signage:
1. **Symbol Binding:** Stacking 6+ arrows confuses arrow-to-text assignment.
2. **Temporary Overrides:** Paper notices pasted over permanent signs are ignored.
3. **Route Closures:** Red tape or maintenance crosses are overlooked.
4. **Egocentric Rotation:** Models struggle to orient 3D space after a viewer turns 90° or 180°.
5. **Hallucination on Absent Destinations:** Models invent directions rather than stating `NOT_INDICATED`.

### The Sanket Solution
Sanket is a **procedural visual task factory** that generates realistic multi-script (Hindi + English) signboards, questions, and ground-truth answers derived **strictly from architectural venue topology graphs using Dijkstra's shortest path algorithm—never from another AI model**. Every single task carries a cryptographic audit receipt verifying dual-path solver agreement, render fidelity, and visibility.

---

## 5 Mandatory Deliverables Matrix

This submission fulfills all five required components specified in Section 4 (*"Submission Deliverables & Evaluation Criteria"*) of the Innodata Hackathon Participant Guide:

| # | Innodata Hackathon Deliverable | Sanket Implementation Artifact | Canonical Repository Path(s) |
|---|---|---|---|
| **1** | **Runnable Source Code** | Complete reproducible environment, Typer CLI, Makefile automation, multi-stage Docker container | • [`Makefile`](Makefile)<br>• [`Dockerfile`](Dockerfile)<br>• [`pyproject.toml`](pyproject.toml)<br>• [`requirements.txt`](requirements.txt)<br>• [`sanket/api/main.py`](sanket/api/main.py) |
| **2** | **Sample Outputs (Track 2)** | 23 balanced sample tasks across 6 question types, counterfactual minimal pairs, real-world photos, and scenes | • [`data/sample_tasks/tasks.jsonl`](data/sample_tasks/tasks.jsonl)<br>• [`data/sample_tasks/images/`](data/sample_tasks/images/)<br>• [`data/sample_tasks/scenes/`](data/sample_tasks/scenes/)<br>• [`data/real_photos/`](data/real_photos/) |
| **3** | **Validation Evidence** | Dual-path solver agreement, DOM render fidelity, visibility checks, 285 passing unit tests, human audit log | • [`reports/validation_report.md`](reports/validation_report.md)<br>• [`data/human_audit.csv`](data/human_audit.csv)<br>• [`reports/figures/`](reports/figures/)<br>• [`scripts/smoke_test.py`](scripts/smoke_test.py) |
| **4** | **Technical Explanation** | Comprehensive technical design, architectural proofs, model evaluation methodology, and dataset card | • [`docs/architecture.md`](docs/architecture.md)<br>• [`docs/dataset_card.md`](docs/dataset_card.md)<br>• [`docs/prd.md`](docs/prd.md)<br>• [`reports/findings_report.md`](reports/findings_report.md) |
| **5** | **Walkthrough Demo** | Single-command full-stack UI (FastAPI + React) with task generation, route solver, receipt inspection, and failure gallery | • [`http://localhost:8501`](http://localhost:8501)<br>• [`frontend/src/`](frontend/src/)<br>• Section 6 below (Demo Script & Guide) |

---

## 1. Deliverable 1: Runnable Source Code & Execution Instructions

### A. Quick Start (Standard Local Environment)

```bash
# 1. Clone repository and setup environment
git clone https://github.com/aarushgoel025/Sanket.git
cd Sanket

# 2. Setup virtual environment & headless Chromium dependencies
make setup
# Alternatively: pip install -r requirements.txt && playwright install --with-deps chromium

# 3. Run complete verification (Linter + 285 Unit Tests + 6-Task Smoke Test)
make verify-all

# 4. Launch unified full-stack application (FastAPI Backend + React Frontend)
make demo
# Open http://localhost:8501 in your browser
```

### B. Single-Command Docker Execution

Sanket provides a multi-stage `Dockerfile` that builds the React frontend in Node 20 and packages the headless Chromium rendering engine with Noto Sans & Devanagari fonts into a clean Python 3.11 container:

```bash
# Build Docker image
docker build -t sanket:latest .

# Run container (exposes port 8501)
docker run -p 8501:8501 sanket:latest
```

### C. Pipeline Command Reference (`Makefile`)

| Target | Command | Description |
|---|---|---|
| `make test` | `python -m pytest -q` | Runs all 285 unit tests. |
| `make lint` | `python -m ruff check .` | Verifies zero lint or formatting violations. |
| `make smoke` | `python scripts/smoke_test.py` | Generates 6 diverse tasks and validates with Oracle. |
| `make pilot` | `python -m sanket.cli pilot` | Generates 20 tasks and evaluates baseline models. |
| `make build` | `python -m sanket.cli build` | Generates full validated benchmark dataset into `data/full_dataset/`. |
| `make eval` | `python -m sanket.cli eval` | Runs model evaluation harness across image and text modes. |
| `make eval-real` | `python -m sanket.cli eval --set real` | Evaluates real-world station photographs. |
| `make report` | `python -m sanket.cli report` | Re-generates `validation_report.md` and `findings_report.md`. |
| `make demo` | `uvicorn sanket.api.main:app --port 8501` | Launches full-stack React UI on port 8501. |

---

## 2. Deliverable 2: Sample Outputs & Benchmark Tasks

Sample outputs are located in [`data/sample_tasks/`](data/sample_tasks/):
- **Task Specifications:** [`data/sample_tasks/tasks.jsonl`](data/sample_tasks/tasks.jsonl)
- **Rendered Images:** [`data/sample_tasks/images/`](data/sample_tasks/images/) (EXIF metadata completely stripped)
- **Scene Specifications:** [`data/sample_tasks/scenes/`](data/sample_tasks/scenes/)
- **Real-World Station Photos:** [`data/real_photos/`](data/real_photos/) (20 hand-labeled station photographs)

### The 6 Diagnostic Question Types
Every task presents the same invariant 10-option set:
`AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT, CLOSED, NOT_INDICATED`

1. **`DIRECT`**: Evaluates fundamental directional arrow reading.
2. **`BINDING`**: Evaluates symbol-text spatial association on dense grids and gantries with 4–8 stacked destinations.
3. **`CLOSURE`**: Tests detection of physical barricades, red cross overlays, or maintenance tape (`CLOSED`).
4. **`OVERRIDE`**: Evaluates hierarchical reasoning when a temporary paper notice overrides a conflicting permanent metal sign.
5. **`EGOCENTRIC`**: Evaluates mental 3D spatial transformation after an observer turns 90° clockwise, counter-clockwise, or 180°.
6. **`ABSENT`**: Evaluates hallucination resistance when a queried destination is not present on the signboard (`NOT_INDICATED`).

### Counterfactual Minimal Pairs
Located in the sample task set (`pair_role: "a"` and `"b"`): two images differing in exactly one visual primitive (e.g. rotating one arrow 45°, or adding an override notice) where the correct answer flips. If a model predicts the same answer for both, it exposes blind guessing.

---

## 3. Deliverable 3: Validation Evidence & Quality Metrics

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
| **Dual-Path Solver Agreement** | Dijkstra Graph Solver == Independent Direct Reader | **100.0%** (24/24) | **PASS** |
| **DOM Render Fidelity** | Playwright Chromium bounding boxes == Scene spec | **100.0%** (24/24) | **PASS** |
| **Target Evidence Visibility** | Unoccluded evidence area $\ge 90\%$ within viewport | **100.0%** (24/24) | **PASS** |
| **Language Prior Rejection** | Text-only guessing filtered out (blind test) | **96.0%** rejection | **PASS** |
| **Human Audit Concordance** | Independent human spot-check across 23 tasks | **100.0%** (23/23) | **PASS** |
| **Test Suite Coverage** | Unit and integration test suite (`pytest -q`) | **285 / 285 Passed** | **PASS** |

---

## 4. Deliverable 4: Technical Explanation & Methodology

### A. Core Architectural Design: Ground Truth by Construction
Standard visual benchmarks rely on human annotators or LLM labeling, creating subjective errors and circular grading. Sanket solves this by creating **ground truth by construction**:
1. **Venue Layout Graph:** Venues are defined as topological graphs (nodes, 45° bearing edges, physical lengths, open/closed flags).
2. **Shortest Path Computation:** Dijkstra's algorithm computes the shortest open walking path from the observer's junction to the destination.
3. **Relative Bearing Calculation:** The vector angle between the observer's physical heading and the first open edge determines the canonical 8-octant direction.
4. **Independent Reader Verification:** A completely separate code path (`sanket/verify/independent.py`) reads only the sign entries and independently computes the answer. If they do not match, the task is rejected.

### B. Perception vs. Reasoning Split
To pinpoint *why* a model fails, every task is evaluated in two distinct modalities:
- **Image Mode (VLM):** Evaluates the raw visual image (pixels, fonts, perspective distortion, clutter).
- **Text Mode (LLM):** Evaluates an equivalent structured text description of the sign entries.
- **The Perception Gap ($\Delta = \text{Text Acc} - \text{Image Acc}$):** Quantifies whether failures stem from symbol binding in vision or logical deduction in language.

### C. Visual Perturbation Knobs
Signboard images are rendered in headless Chromium using Jinja2 templates and augmented with calibrated, seed-controlled visual perturbations:
- **Perspective Tilt (3D Homography):** 0° to 35° camera viewing angles.
- **Sensor Noise & Blur:** Simulates camera motion and low-light CMOS sensor noise.
- **Occlusion & Clutter:** Physical stickers, environmental text, and luggage placed strictly outside evidence regions.
- **Bilingual Typographic Engine:** Embedded Noto Sans and Noto Sans Devanagari fonts ensure zero system-font fallback errors.

---

## 5. Deliverable 5: Walkthrough Demo & Video Presentation Guide

### Live Demo Application
The interactive demo runs on **`http://localhost:8501`** and provides 4 comprehensive views:

1. **Task Playground:**
   - Filter by question type (`DIRECT`, `BINDING`, `CLOSURE`, `OVERRIDE`, `EGOCENTRIC`, `ABSENT`).
   - Inspect rendered signboards with **Target Highlighting**.
   - Interactive **Venue Topology SVG / Matplotlib Route Map** displaying observer node, shortest path, and barricaded corridors.
   - Live **Model Evaluation Harness** (query Oracle, Random Baseline, Always AHEAD, or Gemini 1.5 Flash).
   - Live **Procedural Signboard Synthesizer** (generate new signboards on the fly with custom tilt, clutter, blur, and entries).
2. **Minimal Pairs View:** Side-by-side comparison showing how a single visual change flips the reference answer.
3. **Findings & Figures:** High-resolution interactive publication figures (F1–F6) detailing model performance, difficulty curves, perception gaps, and hallucination rates.
4. **Failure Gallery:** Documented failure cases categorized by error type with real-world consequence stories (missed trains, medical delays).

### Suggested 3-Minute Video Demo Script for Participants

- **0:00 - 0:30 (Problem Statement):** Introduce the real-world danger of vision models misreading signs for visually impaired or elderly travelers.
- **0:30 - 1:15 (Procedural Pipeline & Ground Truth):** Open `http://localhost:8501`. Show the Task Playground. Explain how the gold answer comes from graph shortest-path math, not another AI model.
- **1:15 - 1:50 (Live Generation & Receipt Verification):** Open the Synthesizer drawer. Adjust perspective tilt and clutter sliders. Click *"Generate Task & Verify Receipts"*. Show Playwright rendering the new sign live and the dual-path verification receipt showing 100% agreement.
- **1:50 - 2:30 (Model Evaluation & Failure Modes):** Query Gemini or Random Baseline on an `OVERRIDE` or `BINDING` task. Show how the model confuses stacked arrows.
- **2:30 - 3:00 (Findings & Ecological Validity):** Switch to the *Findings & Figures* tab. Highlight Figure F3 (Perception Gap) and the synthetic-to-real transfer validation on hand-labeled station photographs.

---

## Conclusion & Compliance Declaration

Sanket satisfies all technical, architectural, and evaluation standards of Track 2:
- ✅ **Automated & Reproducible:** Zero unseeded randomness, deterministic seeds, and Makefile automation.
- ✅ **Audit-Proof Ground Truth:** Graph-derived gold references with dual cryptographic verification receipts.
- ✅ **Ecological Realism:** Multi-script Indic signage, physical closures, temporary overrides, and real station validation.
- ✅ **Execution-Ready:** Docker container and standalone local execution passing 100% of checks.
