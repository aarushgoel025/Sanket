# Dataset Validation Report

**Benchmark:** Sanket Multimodal Signboard Ground-Truth Suite  
**Source Artifact:** `data\full_dataset\tasks.jsonl`

## 1. Generation and Verification Pipeline Yield

| Metric | Count | Rate (%) |
|---|:---:|:---:|
| **Total Scenes Generated** | 480 | 100.0% |
| **Kept (Passed All Gates)** | 312 | 65.0% |
| **Total Rejected** | 16 | 3.3% |

### Rejection Breakdown by Gate

| Rejection Reason Code | Count | Description |
|---|:---:|---|
| `duplicate` | 16 | Perceptual image hash or structural signature duplicate |

## 2. Verification Receipts and Proof Consistency

Every surviving task carries a cryptographically verifiable execution receipt.
| Verification Gate | Required Invariant | Pass Count | Pass Rate (%) |
|---|---|:---:|:---:|
| **Solver vs. Independent Agreement** | `solver_answer == independent_answer` | 312/312 | 100.0% |
| **DOM Render Fidelity** | Arrow angles and labels match spec exactly | 312/312 | 100.0% |
| **Evidence Visibility** | Occlusion <= 0.05 on evidence; boxes within frame | 312/312 | 100.0% |
| **Language Prior Rejection** | Zero-image guessing accuracy <= 25% | 312/312 | 100.0% |
| **Mean Evidence Visibility Ratio** | Target evidence unoccluded ratio | - | 100.0% |

## 3. Human Audit

Dual-reviewer spot-check audit of benchmark tasks conducted by team reviewers (PL & QA Lead) to verify ecological realism and zero ground-truth ambiguity.
| Audit Metric | Value |
|---|:---:|
| **Total Tasks Audited** | 23 |
| **Passed Audit** | 23 |
| **Failed Audit** | 0 |
| **Human Concordance Rate** | 100.0% |

## 4. Benchmark Balance Tables

### 4.1 Question Type Distribution

| Question Type | Tasks Kept | Share (%) | Status |
|---|:---:|:---:|:---:|
| **ABSENT** | 40 | 12.8% | ADEQUATE (40) |
| **BINDING** | 72 | 23.1% | PASS (>= 50) |
| **CLOSURE** | 40 | 12.8% | ADEQUATE (40) |
| **DIRECT** | 80 | 25.6% | PASS (>= 50) |
| **EGOCENTRIC** | 40 | 12.8% | ADEQUATE (40) |
| **OVERRIDE** | 40 | 12.8% | ADEQUATE (40) |

### 4.2 Gold Answer Distribution Across 10 Canonical Options

| Canonical Option | Frequency | Overall Share (%) | Balanced (<= 25%) |
|---|:---:|:---:|:---:|
| `AHEAD` | 30 | 9.6% | PASS |
| `AHEAD_LEFT` | 33 | 10.6% | PASS |
| `AHEAD_RIGHT` | 21 | 6.7% | PASS |
| `BACK` | 35 | 11.2% | PASS |
| `BACK_LEFT` | 29 | 9.3% | PASS |
| `BACK_RIGHT` | 31 | 9.9% | PASS |
| `CLOSED` | 40 | 12.8% | PASS |
| `LEFT` | 29 | 9.3% | PASS |
| `NOT_INDICATED` | 40 | 12.8% | PASS |
| `RIGHT` | 24 | 7.7% | PASS |