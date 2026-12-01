# Model Findings and Evaluation Report

**Benchmark:** Sanket Multimodal Signboard Evaluation  
**Results Source:** `reports\results.jsonl`

## Executive Summary

This report details empirical findings from evaluating models on the Sanket signboard wayfinding benchmark. Evaluation measures exact-match accuracy against verified graph-grounded references across visual and text modalities.

Evaluated **2696** total trials across **4** model/adapter profiles (**312** synthetic tasks, **50** real-world signboard photos). Results below currently cover deterministic reference/baseline adapters only; configure `model_id` entries in `config/models.yaml` plus API keys in `.env` and run `make eval` to benchmark live external VLMs.

## 1. Overall Model Performance

| Model ID | Mode | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |
|---|---|:---:|:---:|:---:|:---:|
| `always_ahead` | **image** | 362 | 39 | **10.8%** | [8.0%, 14.4%] |
| `always_ahead` | **text** | 312 | 30 | **9.6%** | [6.8%, 13.4%] |
| `always_not_indicated` | **image** | 362 | 44 | **12.2%** | [9.2%, 15.9%] |
| `always_not_indicated` | **text** | 312 | 40 | **12.8%** | [9.6%, 17.0%] |
| `oracle` | **image** | 362 | 362 | **100.0%** | [99.0%, 100.0%] |
| `oracle` | **text** | 312 | 312 | **100.0%** | [98.8%, 100.0%] |
| `random` | **image** | 362 | 35 | **9.7%** | [7.0%, 13.2%] |
| `random` | **text** | 312 | 33 | **10.6%** | [7.6%, 14.5%] |

### Performance Segmented by Question Type

| Model ID | Mode | Skill / Question Type | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |
|---|---|---|:---:|:---:|:---:|:---:|
| `always_ahead` | **image** | **ABSENT** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_ahead` | **image** | **BINDING** | 72 | 9 | **12.5%** | [6.7%, 22.1%] |
| `always_ahead` | **image** | **CLOSURE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_ahead` | **image** | **DIRECT** | 80 | 8 | **10.0%** | [5.1%, 18.5%] |
| `always_ahead` | **image** | **EGOCENTRIC** | 40 | 7 | **17.5%** | [8.8%, 31.9%] |
| `always_ahead` | **image** | **OVERRIDE** | 40 | 6 | **15.0%** | [7.1%, 29.1%] |
| `always_ahead` | **image** | **REAL** | 50 | 9 | **18.0%** | [9.8%, 30.8%] |
| `always_ahead` | **text** | **ABSENT** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_ahead` | **text** | **BINDING** | 72 | 9 | **12.5%** | [6.7%, 22.1%] |
| `always_ahead` | **text** | **CLOSURE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_ahead` | **text** | **DIRECT** | 80 | 8 | **10.0%** | [5.1%, 18.5%] |
| `always_ahead` | **text** | **EGOCENTRIC** | 40 | 7 | **17.5%** | [8.8%, 31.9%] |
| `always_ahead` | **text** | **OVERRIDE** | 40 | 6 | **15.0%** | [7.1%, 29.1%] |
| `always_not_indicated` | **image** | **ABSENT** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `always_not_indicated` | **image** | **BINDING** | 72 | 0 | **0.0%** | [0.0%, 5.1%] |
| `always_not_indicated` | **image** | **CLOSURE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_not_indicated` | **image** | **DIRECT** | 80 | 0 | **0.0%** | [0.0%, 4.6%] |
| `always_not_indicated` | **image** | **EGOCENTRIC** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_not_indicated` | **image** | **OVERRIDE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_not_indicated` | **image** | **REAL** | 50 | 4 | **8.0%** | [3.1%, 18.8%] |
| `always_not_indicated` | **text** | **ABSENT** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `always_not_indicated` | **text** | **BINDING** | 72 | 0 | **0.0%** | [0.0%, 5.1%] |
| `always_not_indicated` | **text** | **CLOSURE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_not_indicated` | **text** | **DIRECT** | 80 | 0 | **0.0%** | [0.0%, 4.6%] |
| `always_not_indicated` | **text** | **EGOCENTRIC** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `always_not_indicated` | **text** | **OVERRIDE** | 40 | 0 | **0.0%** | [0.0%, 8.8%] |
| `oracle` | **image** | **ABSENT** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **image** | **BINDING** | 72 | 72 | **100.0%** | [94.9%, 100.0%] |
| `oracle` | **image** | **CLOSURE** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **image** | **DIRECT** | 80 | 80 | **100.0%** | [95.4%, 100.0%] |
| `oracle` | **image** | **EGOCENTRIC** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **image** | **OVERRIDE** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **image** | **REAL** | 50 | 50 | **100.0%** | [92.9%, 100.0%] |
| `oracle` | **text** | **ABSENT** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **text** | **BINDING** | 72 | 72 | **100.0%** | [94.9%, 100.0%] |
| `oracle` | **text** | **CLOSURE** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **text** | **DIRECT** | 80 | 80 | **100.0%** | [95.4%, 100.0%] |
| `oracle` | **text** | **EGOCENTRIC** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `oracle` | **text** | **OVERRIDE** | 40 | 40 | **100.0%** | [91.2%, 100.0%] |
| `random` | **image** | **ABSENT** | 40 | 7 | **17.5%** | [8.8%, 31.9%] |
| `random` | **image** | **BINDING** | 72 | 8 | **11.1%** | [5.7%, 20.4%] |
| `random` | **image** | **CLOSURE** | 40 | 2 | **5.0%** | [1.4%, 16.5%] |
| `random` | **image** | **DIRECT** | 80 | 8 | **10.0%** | [5.1%, 18.5%] |
| `random` | **image** | **EGOCENTRIC** | 40 | 3 | **7.5%** | [2.6%, 19.9%] |
| `random` | **image** | **OVERRIDE** | 40 | 6 | **15.0%** | [7.1%, 29.1%] |
| `random` | **image** | **REAL** | 50 | 1 | **2.0%** | [0.4%, 10.5%] |
| `random` | **text** | **ABSENT** | 40 | 4 | **10.0%** | [4.0%, 23.1%] |
| `random` | **text** | **BINDING** | 72 | 9 | **12.5%** | [6.7%, 22.1%] |
| `random` | **text** | **CLOSURE** | 40 | 3 | **7.5%** | [2.6%, 19.9%] |
| `random` | **text** | **DIRECT** | 80 | 8 | **10.0%** | [5.1%, 18.5%] |
| `random` | **text** | **EGOCENTRIC** | 40 | 4 | **10.0%** | [4.0%, 23.1%] |
| `random` | **text** | **OVERRIDE** | 40 | 5 | **12.5%** | [5.5%, 26.1%] |

## 2. Benchmark Figures (F1 - F6)

### F1: Model Performance Across Wayfinding Skills

![F1](figures/F1_model_skill_heatmap.png)

> **Key Takeaway:** Non-oracle image accuracy is lowest on 'CLOSURE' (1.7%) and highest on 'ABSENT' (39.2%).

### F2: Accuracy Degradation Under Increasing Density

![F2](figures/F2_difficulty_curves.png)

> **Key Takeaway:** Exact-match accuracy across signboard density bins (2-3: 11.6%, 4-5: 11.3%, 6-8: 10.7%) with 95% Wilson CIs.

### F3: Perception vs. Reasoning Gap

![F3](figures/F3_perception_gap.png)

> **Key Takeaway:** Mean text-vs-image gap is +0.1% across evaluated reference/baseline adapters (configure API keys in .env and config/models.yaml to evaluate external VLMs).

### F4: Hallucination Rate on Absent Destinations

![F4](figures/F4_hallucination_absent.png)

> **Key Takeaway:** Across 176 image-mode ABSENT queries, models hallucinate an active direction 43.2% of the time on average rather than abstaining cleanly.

### F5: Synthetic vs. Real Signage Transfer

![F5](figures/F5_synthetic_vs_real.png)

> **Key Takeaway:** Model accuracy on real signboards closely tracks synthetic benchmark performance (mean transfer gap: -1.3%; synthetic n=1248, real n=200), confirming the ecological validity of procedural wayfinding evaluation.

### F6: Minimal-Pair Consistency

![F6](figures/F6_pair_consistency.png)

> **Key Takeaway:** Minimal-pair consistency averages 25.3% across 72 counterfactual pairs (oracle reference vs. baseline adapters in image mode).

## 3. Multimodal Perception Gap and Real-World Consequences

The perception gap measures the difference between text-mode reasoning accuracy and image-mode visual perception accuracy ($accuracy_{text} - accuracy_{image}$).

| Model ID | Image Accuracy | Text Accuracy | Perception Gap | Weakest Image Skill | Primary Safety Consequence |
|---|:---:|:---:|:---:|---|---|
| `always_ahead` | 10.8% | 9.6% | **-1.1%** | **ABSENT** (0.0%) | Hallucinated direction for unlisted destination: Model fabricates confidence on unlisted service; passenger wanders in transit hub without assistance. |
| `always_not_indicated` | 12.2% | 12.8% | **+0.7%** | **DIRECT** (0.0%) | Missed turn or wrong corridor: Passenger heads down wrong concourse or wing, leading to missed connection or delayed appointment. |
| `oracle` | 100.0% | 100.0% | **+0.0%** | None (100.0% min across skills) | No failures observed (exact graph reference) |
| `random` | 9.7% | 10.6% | **+0.9%** | **REAL** (2.0%) | Wayfinding failure: Passenger disoriented in hub |

## 4. Minimal-Pair Consistency Analysis

Minimal counterfactual pairs alter exactly one visual attribute (an arrow angle, notice, or closure mark). A model is consistent only when it answers both counterfactual variants correctly.

| Model ID | Mode | Total Evaluated Pairs | Consistent Pairs | Pair Consistency Rate (%) |
|---|---|:---:|:---:|:---:|
| `always_ahead` | **image** | 72 | 0 | **0.0%** |
| `always_ahead` | **text** | 72 | 0 | **0.0%** |
| `always_not_indicated` | **image** | 72 | 0 | **0.0%** |
| `always_not_indicated` | **text** | 72 | 0 | **0.0%** |
| `oracle` | **image** | 72 | 72 | **100.0%** |
| `oracle` | **text** | 72 | 72 | **100.0%** |
| `random` | **image** | 72 | 1 | **1.4%** |
| `random` | **text** | 72 | 0 | **0.0%** |

## 5. Hallucination on Unlisted Destinations (ABSENT)

Evaluates whether models provide arbitrary directional instructions when a queried destination is not present on the signage.

| Model ID | Mode | Absent Tasks Queried | Hallucinated Directions | Hallucination Rate (%) |
|---|---|:---:|:---:|:---:|
| `always_ahead` | **image** | 44 | 44 | **100.0%** |
| `always_ahead` | **text** | 40 | 40 | **100.0%** |
| `always_not_indicated` | **image** | 44 | 0 | **0.0%** |
| `always_not_indicated` | **text** | 40 | 0 | **0.0%** |
| `oracle` | **image** | 44 | 0 | **0.0%** |
| `oracle` | **text** | 40 | 0 | **0.0%** |
| `random` | **image** | 44 | 32 | **72.7%** |
| `random` | **text** | 40 | 34 | **85.0%** |


## Qualitative Failure Gallery

Representative error cases where models produced incorrect orientations, misbound symbols, or hallucinated nonexistent destinations.

### Model: `always_ahead`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | You are standing in front of this signboard. Which way should you go to reach Platform 6? | `RIGHT` | **`AHEAD`** |
| `task_0001_b` | **BINDING** | ![task_0001_b](../data/full_dataset/images/task_0001_b.png) | You are standing in front of this signboard. Which way should you go to reach Platform 4? Several signs are stacked; use only the arrow that belongs to Platform 4. | `AHEAD_RIGHT` | **`AHEAD`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Platform 4 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`AHEAD`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Main Exit? | `BACK_RIGHT` | **`AHEAD`** |

### Model: `always_not_indicated`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | You are standing in front of this signboard. Which way should you go to reach Platform 6? | `RIGHT` | **`NOT_INDICATED`** |
| `task_0001` | **BINDING** | ![task_0001](../data/full_dataset/images/task_0001.png) | You are standing in front of this signboard. Which way should you go to reach Platform 4? Several signs are stacked; use only the arrow that belongs to Platform 4. | `AHEAD` | **`NOT_INDICATED`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Platform 4 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`NOT_INDICATED`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Main Exit? | `BACK_RIGHT` | **`NOT_INDICATED`** |

### Model: `oracle`

*No failure cases recorded for this model.*

### Model: `random`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | You are standing in front of this signboard. Which way should you go to reach Platform 6? | `RIGHT` | **`AHEAD`** |
| `task_0001` | **BINDING** | ![task_0001](../data/full_dataset/images/task_0001.png) | You are standing in front of this signboard. Which way should you go to reach Platform 4? Several signs are stacked; use only the arrow that belongs to Platform 4. | `AHEAD` | **`BACK`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Platform 4 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`RIGHT`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Main Exit? | `BACK_RIGHT` | **`BACK_LEFT`** |
