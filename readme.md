# Sanket: Visual Task Factory for Wayfinding Benchmarks

> [!IMPORTANT]
> **Innodata AI Hackathon Submission — Track 2: Visual Task Factory**  
> Complete evaluation artifacts, deliverables matrix, and reproduction guides live in **[`SUBMISSION.md`](SUBMISSION.md)**:
> - **Visual Task Factory (`267` Verified Synthetic + `50` Real Signage Tasks):** Ground truth computed deterministically from **4 architectural venue topology graphs** (`railway_station`, `hospital`, `metro_interchange`, `airport_terminal`) across **7 reasoning skills** (including chained 2-board **`MULTI_HOP`**), **Hindi Devanagari + Tamil** multilingual boards (including English-hidden signs), **OpenCV post-augmentation pixel verification**, **live LLM blind filtering**, **`62` counterfactual minimal pairs**, RLVR/Inspect JSONL exports, and a full-stack React + FastAPI web app (`make demo` on `http://localhost:8501`).
> - **Archive Note:** Early prompt scratchpads and the single companion Harbor CLI task package (`pallets/click`) are preserved under [`docs/archive/`](docs/archive/), while `click.BEARING` powers `sanket eval --direction`.

**A verified multimodal benchmark factory for wayfinding and directional signage.**  
*(Sanket / संकेत is the Hindi word for "sign", "signal", or "indicator".)*

Sanket procedurally renders railway, hospital, metro, and airport signboard scenes, contextual wayfinding questions, and exact reference answers derived strictly from venue layout graphs (`Dijkstra shortest path` + standalone vector verification) — **never from an AI model**. It isolates visual perception failures from logical reasoning across rendered images, structured scene text, and real-world photographs.

---

## Key Differentiators

1. **Ground Truth by Construction**: Gold answers originate strictly from [sanket/graph/solver.py](sanket/graph/solver.py) and [sanket/graph/orientation.py](sanket/graph/orientation.py), cross-checked against a completely independent 2D unit-vector cosine reader in [sanket/verify/independent.py](sanket/verify/independent.py) (zero imports from `sanket.graph`).
2. **Defense-in-Depth Verification Receipts**: Every kept task passes dual-path solver agreement (`267/267`), DOM angle/label fidelity (`267/267`), OpenCV final-PNG ROI contrast & overlay inspection ([sanket/verify/pixel_verify.py](sanket/verify/pixel_verify.py), `267/267`), evidence visibility (`occluded_ratio <= 0.10`), perceptual deduplication, and mutation-tested verification gates ([tests/test_mutation_verifier.py](tests/test_mutation_verifier.py)).
3. **Live Blind-Test Anti-Leakage Filtering**: With cross-template question mixing and live zero-image filtering (`openai/gpt-4o-mini` @ threshold `< 0.5`), `78` text-guessable candidates (`40` `ABSENT`, `14` `MULTI_HOP`, `7` `BINDING`, `6` `EGOCENTRIC`, `4` `OVERRIDE`, `4` `CLOSURE`, `3` `DIRECT`) were automatically rejected before entering `data/full_dataset/`.
4. **Counterfactual Minimal Pairs (Rotation + Closure Toggle)**: `62` minimal pairs (`124` tasks across `DIRECT`, `BINDING`, `CLOSURE`, `EGOCENTRIC`, and `MULTI_HOP`) test whether changing a single arrow by 45° or toggling a red `CLOSED` badge actually updates model predictions.
5. **Perception vs. Reasoning Split + Multi-Hop Graphs**: Pairing raw pixels (`image` mode) with scene descriptions (`text` mode) quantifies the **Perception Gap**, while `MULTI_HOP` forces sequential 2-board graph lookup.
6. **RLVR & Eval-Harness Ready**: `sanket export --format rlvr|inspect` exports verified benchmark tasks directly into deterministic-reward post-training and eval-harness JSONL formats.

---

## Quickstart

Follow these steps on Python `3.12+`:

### 1. Clone & Setup

```bash
git clone https://github.com/aarushgoel025/Sanket.git sanket
cd sanket

cp .env.example .env
make setup
```

### 2. Verify Installation & Tests

```bash
# Run lint and format checks
make lint

# Run complete unit + Playwright integration test suite
make test

# Run the end-to-end 6-task smoke check
make smoke
```

### 3. Pipeline Workflow

```bash
# Build 4-venue, 7-skill dataset into data/full_dataset/
make build
# (Pass --live-blind after configuring .env to filter text priors using models.yaml's blind_model)

# Evaluate configured models in image and text modes (cached in data/cache/, resumable)
make eval

# Optional: slice evaluation by octant bearing (uses Click BEARING parameter type)
python -m sanket.cli eval --direction AHEAD_RIGHT

# Evaluate real-world signboard photo benchmark (R001-R050)
make eval-real

# Generate validation_report.md, findings_report.md, and figures F1-F6
make report

# Export verified dataset into RLVR or Inspect JSONL
make export

# Build React frontend bundle (required once on a fresh clone before `make demo`)
make build-ui

# Launch FastAPI + React web app on http://localhost:8501
make demo
```

---

## Docker Deployment

[`Dockerfile`](Dockerfile) targets `python:3.12-slim` (matching `numpy==2.5.4`), installs Playwright Chromium + Node 20 frontend assets, and configures [`pyproject.toml`](pyproject.toml) with full API (`fastapi`, `uvicorn`) and runtime dependencies:

```bash
docker build -t sanket .
docker run -p 8501:8501 sanket
```

Open `http://localhost:8501` in your browser.

---

## Question Types & Answer Contract

Every task presents a question and the **same fixed 10 canonical options in invariant order**:
```
AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT, CLOSED, NOT_INDICATED
```

| Question Type | Count Kept | Wayfinding Capability Tested |
|---|:---:|---|
| **DIRECT** | 43 | Reading the primary directional arrow for a single destination. |
| **BINDING** | 43 | Associating stacked/grid arrows with destinations across English, Hindi Devanagari, and Tamil scripts (including English-hidden boards). |
| **CLOSURE** | 41 | Detecting physical route barricades / `CLOSED` overlays (paired with open counterfactual variants). |
| **OVERRIDE** | 30 | Resolving temporary amber notice plaques that supersede conflicting permanent arrows. |
| **EGOCENTRIC** | 43 | Mentally rotating headings after an observer turn (`+90°`, `+180°`, `+270°`). |
| **ABSENT** | 25 | Abstaining cleanly (`NOT_INDICATED`) when the queried destination is absent from the signboard. |
| **MULTI_HOP** | 42 | Following Board 1's concourse transfer pointer to select and read the matching Board 2A/2B signpost. |

---

## Validation Summary (`reports/validation_report.md`)

Generated from [`data/full_dataset/tasks.jsonl`](data/full_dataset/tasks.jsonl), [`data/full_dataset/build_stats.json`](data/full_dataset/build_stats.json), [`data/full_dataset/rejected.jsonl`](data/full_dataset/rejected.jsonl), [`data/human_audit.csv`](data/human_audit.csv), and [`data/real_photos/real_tasks.jsonl`](data/real_photos/real_tasks.jsonl):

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

- **Factory Throughput:** `455` raw candidates -> `267` kept verified tasks (`58.7%` yield, **`6.62` tasks/min** over `2421.63s` with live LLM blind filtering).
<!-- stats:end VALIDATION_SUMMARY -->

---

## Findings Summary (`reports/findings_report.md`)

Empirical findings compiled from [`reports/results.jsonl`](reports/results.jsonl) (**`3,091` clean trials**, `prompt_version=v2`, `0` error rows retained across **6 live external VLM models** + **4 baselines**):

### Evaluation Coverage & Results by Split

> [!NOTE]
> Live model coverage is uneven across splits due to external provider quotas rather than dataset omissions: all 6 live VLMs completed the full **50-photo real benchmark (`0` errors)**, whereas on the 267-task synthetic benchmark (`534` image+text trials), OpenRouter trial credits (`$0.175`) hit `402 Payment Required`, `:free` models hit their `50 RPD` cap, and Google `gemini-2.5-flash` hit its `500 RPD` cap after completing `50` real, `266/267` synthetic image, and `184/267` synthetic text trials (`gemini-3.1-flash-lite` stopped after `5` synthetic image trials when live calls were halted).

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

### Key Empirical Findings

1. **Strong Differentiation Across 6 Live Models on Real Photos (`30%` -> `92%`):** `z-ai/glm-5.3-flash` leads (`92.0%`), followed by `qwen/qwen3.7-flash` (`90.0%`), `gemini-3.1-flash-lite` (`84.0%`), `nvidia/nemotron-3.5-super-vl:free` (`80.0%`), `gemini-2.5-flash` (`74.0%`), and `amazon/nova-lite-v1` (`30.0%`, hallucinating on all `4` real `NOT_INDICATED` boards).
2. **Benchmark Resists Saturation (`55.6%` Image on `gemini-2.5-flash`):** Across `266` synthetic image tasks, `gemini-2.5-flash` struggles severely on **`OVERRIDE` (`26.7%`, `8/30`)**, **`EGOCENTRIC` (`34.9%`, `15/43`)**, **`MULTI_HOP` (`47.6%`, `20/42`)**, and **`BINDING` (`51.2%`, `22/43`)**, while handling **`CLOSURE` (`75.6%`, `31/41`)** and **`ABSENT` (`100.0%`, `25/25`; `3.5%` hallucination across `29` absent queries)** better.
3. **Massive Visual Perception Gap (`+37.5 pp` Matched):** On the `184` synthetic tasks evaluated in both modes, `gemini-2.5-flash` scores **`90.2%`** (`166/184`) from structured scene text vs. **`52.7%`** from raw images, isolating visual perception/script/notice linking as the dominant failure bottleneck.
4. **Counterfactual Fragility (`27.4%` vs `85.5%`):** Across all `62` counterfactual minimal pairs, `gemini-2.5-flash` answers both pair variants consistently **`27.4%`** (`17/62`) of the time in image mode vs. **`85.5%`** (`53/62`) in text mode.

### Current Limitations & Transparency Notes

- **Uneven Synthetic Model Coverage:** Paid OpenRouter models hit credit limits and free-tier models hit `50 RPD` (`nvidia`) / `500 RPD` (`gemini-2.5-flash`) limits before completing full synthetic sweeps across all 5 families. Exact per-split counts are reported in `reports/findings_report.md` and plotted with cell sample counts (`n=...`) in `F1`–`F6`.
- **Single-Reviewer Real Photos & Sample Human Audit:** The `50` real photos were labelled by one annotator without dual-annotator IAA (`data/real_photos/SOURCES.md`), and `21/267` stratified synthetic tasks were visually audited in `data/human_audit.csv` (`246/267` remain `unaudited` in `tasks.jsonl`).
- **2-Board Planar Topology:** `MULTI_HOP` chains two co-rendered planar signboards rather than full 3D street-view panoramas.

---

## Publication Figures

| Figure | Chart Type | Diagnostic Signal |
|---|---|---|
| **F1** | Model $\times$ Skill Heatmap | Accuracy across all 7 synthetic skills + `REAL` with cell sample counts (`n=...`). |
| **F2** | Accuracy vs. Board Density | Degradation across 2–3, 4–5, and 6–8 signboard entries with 95% Wilson CIs. |
| **F3** | Image vs. Text Mode | Isolates the **Perception Gap** (`accuracy_text - accuracy_image`). |
| **F4** | Hallucination on ABSENT | Rate of fabricated directions when queried destination is missing. |
| **F5** | Synthetic vs. Real Transfer | Agreement and ecological transfer between procedural boards and real photos. |
| **F6** | Minimal-Pair Consistency | Joint accuracy across counterfactual 45° rotations and closure toggles. |

---

## Repository Tree

```
sanket/
├── .github/workflows/ci.yml  # Automated lint, format, and unit verification workflow
├── assets/
│   ├── fonts/                # Open-licence Noto Sans, Devanagari & Tamil TTF fonts
│   ├── icons/                # Custom wayfinding SVG pictograms
│   └── templates/            # Jinja2 HTML signboard templates (list, grid, gantry, multihop)
├── config/
│   ├── venues/               # 4 venue topology graphs (railway, hospital, metro, airport)
│   ├── default.yaml          # Quotas, blind threshold (0.5), prompt_version (v2), knobs
│   ├── models.yaml           # Configured VLM profiles (Gemini, OpenRouter, Mistral)
│   └── consequences.yaml     # Qualitative real-world failure consequences
├── data/
│   ├── full_dataset/         # 267 verified tasks, receipts, rejected.jsonl, rlvr/inspect exports
│   ├── sample_tasks/         # 27 committed sample tasks + scenes + receipts
│   ├── real_photos/          # 50 hand-labelled real signboard photos (EXIF stripped)
│   ├── human_audit.csv       # 21 stratified visually audited rows
│   └── cache/                # SQLite evaluation response cache (gitignored)
├── demo/                     # Secondary Streamlit viewer
├── docs/
│   ├── archive/              # Archived Harbor click-octant-bearing package & prompt notes
│   ├── architecture.md       # System design & verification math
│   ├── dataset_card.md       # Dataset card & schema notes
│   └── rules.md              # Engineering & determinism contracts
├── frontend/                 # Primary React + TypeScript + Tailwind interactive web UI
├── reports/
│   ├── results.jsonl         # 3,091 recorded evaluation trials
│   ├── validation_report.md  # Dataset build yield, receipts & balance tables
│   ├── findings_report.md    # Multi-VLM findings, coverage matrix & failure gallery
│   └── figures/              # Publication charts (F1 to F6)
├── sanket/
│   ├── analysis/             # Metrics, heatmaps, failure gallery, report compiler
│   ├── api/                  # FastAPI backend server serving UI & REST endpoints
│   ├── evaluate/             # Resumable runner, parser, scorer, prompts, adapters
│   ├── generator/            # Scene builder, Playwright renderer, augmentations
│   ├── graph/                # Orientation geometry & Dijkstra shortest-path solver
│   ├── pipeline/             # Build orchestrator, deduplication, minimal pairs
│   ├── questions/            # Cross-template questions, option contract, Click BEARING type
│   ├── verify/               # Standalone vector reader, OpenCV pixel check, blind filter, receipts
│   ├── cli.py                # Typer CLI (build, eval --direction, report, export)
│   └── schema.py             # Single source-of-truth Pydantic models
├── scripts/                  # Smoke test, font downloader, EXIF strip & real-task checker
├── tests/                    # Pytest & mutation verification suite
├── Dockerfile                # Python 3.12 + Playwright Chromium + Node 20 container
├── Makefile                  # setup, lint, test, smoke, pilot, build, eval, report, export, demo
├── pyproject.toml            # Package metadata & dependencies
├── SUBMISSION.md             # Innodata Track 2 submission summary
└── readme.md                 # Project documentation
```

---

## Ethics & Compliance

- **No Personal Data**: Real photos contain public wayfinding signage only; no faces, people, or credentials.
- **Privacy Enforcement**: All PNG and JPG assets have EXIF/chunk metadata stripped.
- **Fictional Issuers**: Procedural stations, hospitals, metro hubs, and airports are fictional and watermarked `"SYNTHETIC"`.
- **Licenses**: Code is released under MIT; Noto Sans, Devanagari, and Tamil fonts carry SIL Open Font License (OFL).
