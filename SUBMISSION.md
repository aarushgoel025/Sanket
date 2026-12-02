# Innodata AI Hackathon — Final Submission (Track 2: Visual Task Factory)

**Project Name:** Sanket (संकेत) — Verified Multimodal Benchmark Factory for Wayfinding & Directional Signage  
**Track:** **Track 2 — Visual Task Factory**  
**Event:** Innodata AI Hackathon (Hack2Skill)  
**Interactive Demo App:** `make demo` -> `http://localhost:8501`  
**Repository Architecture:** Python Package + Headless Chromium Rendering Engine + FastAPI Backend + React/TypeScript Frontend

---

## Executive Summary

Frontier vision-language models score high on clean optical character recognition (OCR), yet **reading text is not visual wayfinding**. In railway stations, metro interchanges, hospitals, and airport terminals, misbinding an adjacent arrow, ignoring a pasted temporary detour notice, missing a closure badge, failing an egocentric viewer turn, or hallucinating directions for absent destinations causes dangerous real-world routing errors.

**Sanket** is an automated **Visual Task Factory** built around one strict invariant: **ground-truth answers are computed deterministically from architectural venue topology graphs (`Dijkstra shortest path` + standalone 2D vector verification) and never derived from an AI model**. Every generated task emits machine-verifiable receipts spanning independent math verification, Playwright DOM geometry fidelity, post-augmentation OpenCV pixel inspection, evidence visibility, perceptual deduplication, and **live zero-image LLM blind filtering**.

### Verified Benchmark & Evaluation Highlights

- **Pipeline Yield & Cost Telemetry:** `455` raw scene candidates built into **`267` verified synthetic tasks** (`58.7%` yield at `6.62` tasks/min across `2421.63s` with live LLM blind filtering), plus **`62` counterfactual minimal pairs** (`124` paired tasks) and **`50` EXIF-stripped real-world signage photographs** (`R001`–`R050`).
- **Live LLM Blind Filter Impact:** Querying `openai/gpt-4o-mini` without images (threshold `< 0.5` across `3` samples) caught and rejected **`78` leaked tasks** (`40` `ABSENT`, `14` `MULTI_HOP`, `7` `BINDING`, `6` `EGOCENTRIC`, `4` `OVERRIDE`, `4` `CLOSURE`, `3` `DIRECT`), leaving only genuinely visually necessary tasks.
- **No-Saturation Multi-VLM Signal (`3,091` recorded trials, `0` failed API error rows retained):**
  - Across **50/50 real photos**, external VLM architectures span a wide **`30.0%` -> `92.0%`** range (`z-ai/glm-5.3-flash` **92.0%**, `qwen/qwen3.7-flash` **90.0%**, `gemini-3.1-flash-lite` **84.0%**, `nvidia/nemotron-3.5-super-vl:free` **80.0%**, `gemini-2.5-flash` **74.0%**, `amazon/nova-lite-v1` **30.0%**).
  - On the **267-task multilingual/multi-hop synthetic benchmark**, `gemini-2.5-flash` drops to **`55.6%`** (`148/266` image mode), exposing major bottlenecks in **`OVERRIDE` (26.7%)**, **`EGOCENTRIC` (34.9%)**, **`MULTI_HOP` (47.6%)**, and **`BINDING` (51.2%)**.
  - On the matched `184`-task synthetic overlap, `gemini-2.5-flash` achieves **`90.2%`** (`text` mode) vs. **`52.7%`** (`image` mode) — a **`+37.5 pp` Perception Gap** proving reasoning knowledge exists while visual perception breaks down.

---

## Deliverables Matrix

| Deliverable | Description | Artifact Path(s) | Measured Verification |
|---|---|---|---|
| **Visual Task Factory** | Graph-grounded procedural signboard generator across **4 venues** (`railway_station`, `hospital`, `metro_interchange`, `airport_terminal`) and **7 skills** (incl. 2-board `MULTI_HOP`) | • [`sanket/pipeline/build_dataset.py`](sanket/pipeline/build_dataset.py)<br>• [`config/venues/`](config/venues/)<br>• [`assets/templates/`](assets/templates/) | `make build` -> **267/267** verified tasks, `62` counterfactual pairs |
| **Dual-Path & Pixel Verification** | Standalone cosine/dot trigonometry in `independent.py` (0 imports from `sanket.graph`), Playwright DOM check, OpenCV PNG verification, and mutation tests | • [`sanket/verify/independent.py`](sanket/verify/independent.py)<br>• [`sanket/verify/pixel_verify.py`](sanket/verify/pixel_verify.py)<br>• [`tests/test_mutation_verifier.py`](tests/test_mutation_verifier.py) | **100.0%** (`267/267`) solver agreement, DOM fidelity, and OpenCV pixel checks |
| **Live Blind-Test Filter** | Zero-image LLM guessing filter with cross-template phrasing invariance across `DIRECT`/`CLOSURE`/`ABSENT` | • [`sanket/verify/blind_test.py`](sanket/verify/blind_test.py)<br>• [`sanket/questions/templates.py`](sanket/questions/templates.py)<br>• [`data/full_dataset/rejected.jsonl`](data/full_dataset/rejected.jsonl) | **78** leaky candidates rejected by `openai/gpt-4o-mini` (`blind_test_fail`) |
| **Real + Synthetic Evaluation Harness** | Cached, resumable evaluator (`prompt_version=v2`), real-photo benchmark (`R001`–`R050`), RLVR/Inspect exports, and publication figures (`F1`–`F6`) | • [`reports/findings_report.md`](reports/findings_report.md)<br>• [`reports/validation_report.md`](reports/validation_report.md)<br>• [`reports/figures/`](reports/figures/)<br>• [`sanket/cli.py`](sanket/cli.py) | **3,091** recorded trials; `267` tasks exported to RLVR & Inspect JSONL |
| **Full-Stack Containerized UI** | Python 3.12 Docker image (`fastapi`, `uvicorn`, Playwright Chromium, React/Vite bundle) serving interactive route map, target highlighter, live synthesizer, and findings | • [`Dockerfile`](Dockerfile)<br>• [`sanket/api/main.py`](sanket/api/main.py)<br>• [`frontend/src/`](frontend/src/) | `make demo` -> `http://localhost:8501` (`vite build` + `tsc` green) |

*(Historical note: The single companion CLI Harbor package for `pallets/click` and early prompt scratchpads have been moved cleanly into [`docs/archive/`](docs/archive/) while retaining `click.BEARING` inside `sanket eval --direction`.)*

---

## System Architecture

```mermaid
flowchart TD
    subgraph Venue_Graph [1. Venue Topology Graph]
        G[4 Venue Graphs with 45 deg Headings] --> D[Dijkstra Shortest Path]
        D --> A1[Solver Gold Answer]
    end

    subgraph Procedural_Renderer [2. Headless Chromium + Scripts]
        SC[Scene + Multi-Hop + En/Hi/Tamil] --> HTML[Jinja2 + CSS Templates]
        HTML --> PW[Playwright Chromium]
        PW --> DOM[DOM Bounding Boxes + Metadata Strip]
        DOM --> AUG[3D Tilt, Blur, Noise, Lighting, Clutter]
    end

    subgraph Independent_Verifier [3. Independent Multi-Gate Audit]
        SC --> IND[Standalone Vector Reader in independent.py]
        AUG --> PX[OpenCV Pixel & ROI Contrast Check]
        IND --> CMP{A1 == A2 and DOM and Pixel and Blind < 0.5?}
        PX --> CMP
        A1 --> CMP
        CMP -->|Pass| REC[Save Task + Receipt + Pairs]
        CMP -->|Fail| REJ[Log to rejected.jsonl]
    end

    subgraph Evaluation_Harness [4. Evaluation & Export]
        REC --> VLM[Vision Mode: Raw Pixels]
        REC --> LLM[Text Mode: Scene Description]
        VLM --> REP[Perception Gap, F1-F6, Failure Gallery]
        LLM --> REP
        REC --> EXP[sanket export --format rlvr / inspect]
    end
```

### Invariant 10-Option Contract & 7 Wayfinding Skills
All tasks share the fixed answer set in canonical order:
`AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT, CLOSED, NOT_INDICATED`

1. **`DIRECT`** (`43` kept): Primary directional arrow reading.
2. **`BINDING`** (`43` kept): Arrow-to-text spatial association across multi-column grids, gantries, and dense 6–8 entry lists.
3. **`CLOSURE`** (`41` kept): Physical route barricade badges (`CLOSED`), including closure-toggle counterfactual minimal pairs (`CLOSED` <-> open bearing).
4. **`OVERRIDE`** (`30` kept): Temporary amber paper notice superseding a conflicting permanent board direction.
5. **`EGOCENTRIC`** (`43` kept): Mental spatial rotation (`+90°`, `+180°`, `+270°`) relative to viewer reorientation.
6. **`ABSENT`** (`25` kept): Unlisted destination abstention (`NOT_INDICATED`), filtered against text-only guessing priors (`40` weak phrasings rejected).
7. **`MULTI_HOP`** (`42` kept): Sequential 2-board routing (`Board 1` zone pointer -> `Board 2A/2B` final destination arrow).

---

## Validation Metrics (`reports/validation_report.md`)

<!-- stats:start VALIDATION_SUMMARY -->
<!-- stats:start VALIDATION_SUMMARY -->
| Verification Gate | Required Invariant | Measured Result | Pass Rate |
|---|---|---|:---:|
| **Independent Vector Agreement** | `solver.py` == standalone cosine reader (`independent.py`, 0 `sanket.graph` imports) | 267 / 267 | **100.0%** |
| **DOM Render Fidelity** | Arrow orientations & labels match rendered DOM within 1° | 267 / 267 | **100.0%** |
| **Post-Augmentation Pixel Check** | OpenCV metadata strip, ROI contrast, ink stroke ratio, closure/notice pixel cues | 267 / 267 | **100.0%** |
| **Evidence Visibility** | Target occlusion $\le 0.10$ inside viewport (`100.0%` mean visible) | 267 / 267 | **100.0%** |
| **Live Blind Filter (`openai/gpt-4o-mini`)** | Zero-image accuracy `< 0.5` across 3 draws | 267 / 345 base (`78` rejected) | **77.4%** |
| **Stratified Human Audit** | Visual check across all 7 skills & 4 venues (`21` audited in `data/human_audit.csv`; `267` `unaudited`) | 21 / 21 CSV pass | **100.0% (Sample)** |
| **Venue & Script Balance** | `airport_terminal` (70), `hospital` (67), `metro_interchange` (73), `railway_station` (57); `94` English-hidden Hindi/Tamil scenes | 4 venues / 5 script mixes | **PASS** |
| **Option Balance & Real Privacy** | All 10 options $\le 25\%$ ceiling (`7.1%`–`14.2%`); `50` CC/CC0/PD real photos EXIF-stripped | 10/10 options; 0 EXIF chunks | **100.0%** |
<!-- stats:end VALIDATION_SUMMARY -->

- **Factory Throughput:** `455` raw candidates -> `267` kept verified tasks (`58.7%` yield, **`6.62` tasks/min** over `2421.63s` with live LLM blind filtering).
<!-- stats:end VALIDATION_SUMMARY -->

---

## Empirical Model Evaluation Summary (`reports/findings_report.md`)

All **3,091** recorded trials come directly from `reports/results.jsonl` (`prompt_version=v2`, `0` failed API error rows retained). Coverage across live VLMs is uneven by provider tier: all 5 external model families completed the **50-photo real benchmark** (`0` API errors), whereas larger synthetic runs stopped at OpenRouter `$0.175` trial / `50 RPD` `:free` caps and Google's `500 RPD` limit (`gemini-2.5-flash` reached `266/267` synthetic image and `184/267` synthetic text; `gemini-3.1-flash-lite` reached `5/267` synthetic image before live evaluations halted).

<!-- stats:start FINDINGS_TABLE -->
<!-- stats:start FINDINGS_TABLE -->
| Model ID | Real Photos (`image`) | Synthetic (`image`) | Synthetic (`text`) | Matched Synth Gap (`text - image`) | Coverage Status |
|---|:---:|:---:|:---:|:---:|---|
| `oracle` | **100.0%** (50/50) | **100.0%** (267/267) | **100.0%** (267/267) | **+0.0%** (`n=267`) | Full baseline reference |
| `z-ai/glm-5.3-flash` | **92.0%** (46/50) | — | — | — | Full real; OpenRouter cap before synthetic |
| `qwen/qwen3.7-flash` | **90.0%** (45/50) | — | — | — | Full real (`1` unparseable); OpenRouter cap |
| `gemini-3.1-flash-lite` | **84.0%** (42/50) | **80.0%** (4/5) | — | — | Full real; partial synthetic |
| `nvidia/nemotron-3.5-super-vl:free` | **80.0%** (40/50) | — | — | — | Full real; `50 RPD` `:free` limit |
| `gemini-2.5-flash` | **74.0%** (37/50) | **55.6%** (148/266) | **90.2%** (166/184) | **+37.5%** (`n=184`) | Full real; Google `500 RPD` cap |
| `amazon/nova-lite-v1` | **30.0%** (15/50) | — | — | — | Full real; OpenRouter cap before synthetic |
| `always_ahead` | **18.0%** (9/50) | **7.1%** (19/267) | **7.1%** (19/267) | **+0.0%** (`n=267`) | Full baseline reference |
| `always_not_indicated` | **8.0%** (4/50) | **9.4%** (25/267) | **9.4%** (25/267) | **+0.0%** (`n=267`) | Full baseline reference |
| `random` | **6.0%** (3/50) | **9.0%** (24/267) | **11.6%** (31/267) | **+2.6%** (`n=267`) | Full baseline reference |
<!-- stats:end FINDINGS_TABLE -->
<!-- stats:end FINDINGS_TABLE -->

---

## Quick Start & Reproducibility

```bash
# 1. Install dependencies & Chromium (Python 3.12+ recommended)
make setup

# 2. Verify test suite & code checks
make lint
make test

# 3. Rebuild full benchmark dataset across all 4 venues & 7 skills
python -m sanket.cli build --all-venues --multihop

# 4. Generate reports, F1-F6 charts, and RLVR / Inspect exports
make report
make export

# 5. Launch full-stack web application (http://localhost:8501)
make demo
```

Docker deployment:
```bash
docker build -t sanket:latest .
docker run -p 8501:8501 sanket:latest
```
