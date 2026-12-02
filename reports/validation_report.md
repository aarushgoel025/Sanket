# Dataset Validation Report

**Benchmark:** Sanket Multimodal Signboard Ground-Truth Suite  
**Source Artifact:** `data\full_dataset\tasks.jsonl`

## 1. Generation and Verification Pipeline Yield

| Metric | Count | Rate (%) |
|---|:---:|:---:|
| **Total Scenes Generated** | 455 | 100.0% |
| **Kept (Passed All Gates)** | 267 | 58.7% |
| **Total Rejected** | 87 | 19.1% |

### Rejection Breakdown by Gate

| Rejection Reason Code | Count | Description |
|---|:---:|---|
| `blind_test_fail` | 78 | Language model answered correctly without seeing signboard (guessing prior) |
| `duplicate` | 8 | Perceptual image hash or structural signature duplicate |
| `imbalanced` | 1 | Gold answer option exceeded 25% target balance ceiling for question type |

## 2. Verification Receipts and Proof Consistency

Every surviving task carries a machine-verifiable execution receipt.
| Verification Gate | Required Invariant | Pass Count | Pass Rate (%) |
|---|---|:---:|:---:|
| **Solver vs. Independent Agreement** | `solver_answer == independent_answer` | 267/267 | 100.0% |
| **DOM Render Fidelity** | Arrow angles and labels match spec within 1 deg | 267/267 | 100.0% |
| **Post-Augmentation Pixel Check** | Final PNG ROI contrast, strokes, and badges pass | 267/267 | 100.0% |
| **Evidence Visibility** | `occluded_ratio <= 0.10` on evidence; boxes within frame | 267/267 | 100.0% |
| **Language Prior Filter (`openai/gpt-4o-mini`)** | Zero-image accuracy `< 0.5` | 267/345 | 77.4% |
| **Mean Evidence Visibility Ratio** | Target evidence unoccluded ratio | - | 100.0% |

### Factory Throughput & Gate Yield Telemetry

| Telemetry Metric | Measured Value |
|---|:---:|
| **Raw Scenes Attempted** | 455 |
| **Final Kept Tasks (incl. pairs)** | 267 (58.7% yield) |
| **Throughput** | 6.62 verified tasks/min (2421.63s total) |

## 3. Human Audit

Dataset receipt audit state (`data\full_dataset\tasks.jsonl`): `pass=0`, `fail=0`, `unaudited=267`.

External audit log (`data/human_audit.csv`):
| Audit Metric | Value |
|---|:---:|
| **CSV Tasks Audited** | 21 |
| **Passed Audit** | 21 |
| **Failed Audit** | 0 |
| **CSV Concordance Rate** | 100.0% |

## 4. Benchmark Balance Tables

### 4.1 Question Type Distribution

| Question Type | Tasks Kept | Share (%) | Status |
|---|:---:|:---:|:---:|
| **ABSENT** | 25 | 9.4% | LOW (25 < 30) |
| **BINDING** | 43 | 16.1% | ADEQUATE (43) |
| **CLOSURE** | 41 | 15.4% | ADEQUATE (41) |
| **DIRECT** | 43 | 16.1% | ADEQUATE (43) |
| **EGOCENTRIC** | 43 | 16.1% | ADEQUATE (43) |
| **MULTI_HOP** | 42 | 15.7% | ADEQUATE (42) |
| **OVERRIDE** | 30 | 11.2% | ADEQUATE (30) |

### 4.2 Gold Answer Distribution Across 10 Canonical Options

| Canonical Option | Frequency | Overall Share (%) | Balanced (<= 25%) |
|---|:---:|:---:|:---:|
| `AHEAD` | 19 | 7.1% | PASS |
| `AHEAD_LEFT` | 25 | 9.4% | PASS |
| `AHEAD_RIGHT` | 27 | 10.1% | PASS |
| `BACK` | 22 | 8.2% | PASS |
| `BACK_LEFT` | 29 | 10.9% | PASS |
| `BACK_RIGHT` | 26 | 9.7% | PASS |
| `CLOSED` | 30 | 11.2% | PASS |
| `LEFT` | 26 | 9.7% | PASS |
| `NOT_INDICATED` | 25 | 9.4% | PASS |
| `RIGHT` | 38 | 14.2% | PASS |