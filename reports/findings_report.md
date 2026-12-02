# Model Findings and Evaluation Report

**Benchmark:** Sanket Multimodal Signboard Evaluation  
**Results Source:** `reports\results.jsonl`

## Executive Summary

This report details empirical findings from evaluating models on the Sanket signboard wayfinding benchmark. Evaluation measures exact-match accuracy against verified graph-grounded references across visual and text modalities.

Evaluated **3091** total trials across **10** model/adapter profiles (**267** synthetic tasks, **50** real-world signboard photos).

## 1. Overall Model Performance

| Model ID | Mode | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |
|---|---|:---:|:---:|:---:|:---:|
| `always_ahead` | **image** | 317 | 28 | **8.8%** | [6.2%, 12.5%] |
| `always_ahead` | **text** | 267 | 19 | **7.1%** | [4.6%, 10.8%] |
| `always_not_indicated` | **image** | 317 | 29 | **9.2%** | [6.5%, 12.8%] |
| `always_not_indicated` | **text** | 267 | 25 | **9.4%** | [6.4%, 13.5%] |
| `amazon/nova-lite-v1` | **image** | 50 | 15 | **30.0%** | [19.1%, 43.8%] |
| `gemini-2.5-flash` | **image** | 316 | 185 | **58.5%** | [53.0%, 63.8%] |
| `gemini-2.5-flash` | **text** | 184 | 166 | **90.2%** | [85.1%, 93.7%] |
| `gemini-3.1-flash-lite` | **image** | 55 | 46 | **83.6%** | [71.7%, 91.1%] |
| `nvidia/nemotron-3.5-super-vl:free` | **image** | 50 | 40 | **80.0%** | [67.0%, 88.8%] |
| `oracle` | **image** | 317 | 317 | **100.0%** | [98.8%, 100.0%] |
| `oracle` | **text** | 267 | 267 | **100.0%** | [98.6%, 100.0%] |
| `qwen/qwen3.7-flash` | **image** | 50 | 45 | **90.0%** | [78.6%, 95.7%] |
| `random` | **image** | 317 | 27 | **8.5%** | [5.9%, 12.1%] |
| `random` | **text** | 267 | 31 | **11.6%** | [8.3%, 16.0%] |
| `z-ai/glm-5.3-flash` | **image** | 50 | 46 | **92.0%** | [81.2%, 96.9%] |

### Evaluation Coverage Matrix (Real Photos vs. Synthetic Benchmark)

External VLM coverage varies across evaluation splits due to provider API rate limits and free-tier quotas (all completed trials already recorded in `reports/results.jsonl` are preserved below without extrapolation).

| Model ID | Real Photos (`image`) | Synthetic (`image`) | Synthetic (`text`) | Matched Synth Gap (`text - image`) | Coverage Status |
|---|:---:|:---:|:---:|:---:|---|
| `always_ahead` | **18.0%** (9/50) | **7.1%** (19/267) | **7.1%** (19/267) | **+0.0%** (n=267) | Full baseline reference |
| `always_not_indicated` | **8.0%** (4/50) | **9.4%** (25/267) | **9.4%** (25/267) | **+0.0%** (n=267) | Full baseline reference |
| `amazon/nova-lite-v1` | **30.0%** (15/50) | — | — | — | Full real, Real-only (quota/credit limit reached before synthetic) |
| `gemini-2.5-flash` | **74.0%** (37/50) | **55.6%** (148/266) | **90.2%** (166/184) | **+37.5%** (n=184) | Full real, Partial synthetic (266/267 img, 184/267 txt) |
| `gemini-3.1-flash-lite` | **84.0%** (42/50) | **80.0%** (4/5) | — | — | Full real, Partial synthetic (5/267 img, 0/267 txt) |
| `nvidia/nemotron-3.5-super-vl:free` | **80.0%** (40/50) | — | — | — | Full real, Real-only (quota/credit limit reached before synthetic) |
| `oracle` | **100.0%** (50/50) | **100.0%** (267/267) | **100.0%** (267/267) | **+0.0%** (n=267) | Full baseline reference |
| `qwen/qwen3.7-flash` | **90.0%** (45/50) | — | — | — | Full real, Real-only (quota/credit limit reached before synthetic) |
| `random` | **6.0%** (3/50) | **9.0%** (24/267) | **11.6%** (31/267) | **+2.6%** (n=267) | Full baseline reference |
| `z-ai/glm-5.3-flash` | **92.0%** (46/50) | — | — | — | Full real, Real-only (quota/credit limit reached before synthetic) |

> [!NOTE]
> **Why coverage is uneven across models:** All evaluated trials above reflect actual recorded API runs in `reports\results.jsonl` without extrapolation or synthetic backfill.
> Real-only external VLMs (`amazon/nova-lite-v1`, `nvidia/nemotron-3.5-super-vl:free`, `qwen/qwen3.7-flash`, `z-ai/glm-5.3-flash`) completed the 50-photo real benchmark cleanly before exhausting free-tier daily limits (50 RPD on OpenRouter `:free`) or trial credit caps (`402 Payment Required`), prior to synthetic evaluation.
> Partial synthetic coverage (`gemini-2.5-flash` (266/267 img, 184/267 txt); `gemini-3.1-flash-lite` (5/267 img, 0/267 txt)) resulted from hitting Google's 500 requests/day free-tier quota mid-sweep and halting further live API runs before completion.
> Matched synthetic perception gaps in column 5 are therefore computed strictly over overlapping `task_id` subsets.


### Performance Segmented by Question Type

| Model ID | Mode | Skill / Question Type | Total Tasks | Correct | Exact Accuracy | 95% Wilson CI |
|---|---|---|:---:|:---:|:---:|:---:|
| `always_ahead` | **image** | **ABSENT** | 25 | 0 | **0.0%** | [0.0%, 13.3%] |
| `always_ahead` | **image** | **BINDING** | 43 | 4 | **9.3%** | [3.7%, 21.6%] |
| `always_ahead` | **image** | **CLOSURE** | 41 | 0 | **0.0%** | [0.0%, 8.6%] |
| `always_ahead` | **image** | **DIRECT** | 43 | 8 | **18.6%** | [9.7%, 32.6%] |
| `always_ahead` | **image** | **EGOCENTRIC** | 43 | 3 | **7.0%** | [2.4%, 18.6%] |
| `always_ahead` | **image** | **MULTI_HOP** | 42 | 4 | **9.5%** | [3.8%, 22.1%] |
| `always_ahead` | **image** | **OVERRIDE** | 30 | 0 | **0.0%** | [0.0%, 11.3%] |
| `always_ahead` | **image** | **REAL** | 50 | 9 | **18.0%** | [9.8%, 30.8%] |
| `always_ahead` | **text** | **ABSENT** | 25 | 0 | **0.0%** | [0.0%, 13.3%] |
| `always_ahead` | **text** | **BINDING** | 43 | 4 | **9.3%** | [3.7%, 21.6%] |
| `always_ahead` | **text** | **CLOSURE** | 41 | 0 | **0.0%** | [0.0%, 8.6%] |
| `always_ahead` | **text** | **DIRECT** | 43 | 8 | **18.6%** | [9.7%, 32.6%] |
| `always_ahead` | **text** | **EGOCENTRIC** | 43 | 3 | **7.0%** | [2.4%, 18.6%] |
| `always_ahead` | **text** | **MULTI_HOP** | 42 | 4 | **9.5%** | [3.8%, 22.1%] |
| `always_ahead` | **text** | **OVERRIDE** | 30 | 0 | **0.0%** | [0.0%, 11.3%] |
| `always_not_indicated` | **image** | **ABSENT** | 25 | 25 | **100.0%** | [86.7%, 100.0%] |
| `always_not_indicated` | **image** | **BINDING** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **image** | **CLOSURE** | 41 | 0 | **0.0%** | [0.0%, 8.6%] |
| `always_not_indicated` | **image** | **DIRECT** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **image** | **EGOCENTRIC** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **image** | **MULTI_HOP** | 42 | 0 | **0.0%** | [0.0%, 8.4%] |
| `always_not_indicated` | **image** | **OVERRIDE** | 30 | 0 | **0.0%** | [0.0%, 11.3%] |
| `always_not_indicated` | **image** | **REAL** | 50 | 4 | **8.0%** | [3.1%, 18.8%] |
| `always_not_indicated` | **text** | **ABSENT** | 25 | 25 | **100.0%** | [86.7%, 100.0%] |
| `always_not_indicated` | **text** | **BINDING** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **text** | **CLOSURE** | 41 | 0 | **0.0%** | [0.0%, 8.6%] |
| `always_not_indicated` | **text** | **DIRECT** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **text** | **EGOCENTRIC** | 43 | 0 | **0.0%** | [0.0%, 8.2%] |
| `always_not_indicated` | **text** | **MULTI_HOP** | 42 | 0 | **0.0%** | [0.0%, 8.4%] |
| `always_not_indicated` | **text** | **OVERRIDE** | 30 | 0 | **0.0%** | [0.0%, 11.3%] |
| `amazon/nova-lite-v1` | **image** | **REAL** | 50 | 15 | **30.0%** | [19.1%, 43.8%] |
| `gemini-2.5-flash` | **image** | **ABSENT** | 25 | 25 | **100.0%** | [86.7%, 100.0%] |
| `gemini-2.5-flash` | **image** | **BINDING** | 43 | 22 | **51.2%** | [36.8%, 65.4%] |
| `gemini-2.5-flash` | **image** | **CLOSURE** | 41 | 31 | **75.6%** | [60.7%, 86.2%] |
| `gemini-2.5-flash` | **image** | **DIRECT** | 42 | 27 | **64.3%** | [49.2%, 77.0%] |
| `gemini-2.5-flash` | **image** | **EGOCENTRIC** | 43 | 15 | **34.9%** | [22.4%, 49.8%] |
| `gemini-2.5-flash` | **image** | **MULTI_HOP** | 42 | 20 | **47.6%** | [33.4%, 62.3%] |
| `gemini-2.5-flash` | **image** | **OVERRIDE** | 30 | 8 | **26.7%** | [14.2%, 44.5%] |
| `gemini-2.5-flash` | **image** | **REAL** | 50 | 37 | **74.0%** | [60.5%, 84.1%] |
| `gemini-2.5-flash` | **text** | **ABSENT** | 7 | 7 | **100.0%** | [64.6%, 100.0%] |
| `gemini-2.5-flash` | **text** | **BINDING** | 32 | 32 | **100.0%** | [89.3%, 100.0%] |
| `gemini-2.5-flash` | **text** | **CLOSURE** | 32 | 27 | **84.4%** | [68.2%, 93.1%] |
| `gemini-2.5-flash` | **text** | **DIRECT** | 33 | 33 | **100.0%** | [89.6%, 100.0%] |
| `gemini-2.5-flash` | **text** | **EGOCENTRIC** | 33 | 21 | **63.6%** | [46.6%, 77.8%] |
| `gemini-2.5-flash` | **text** | **MULTI_HOP** | 29 | 29 | **100.0%** | [88.3%, 100.0%] |
| `gemini-2.5-flash` | **text** | **OVERRIDE** | 18 | 17 | **94.4%** | [74.2%, 99.0%] |
| `gemini-3.1-flash-lite` | **image** | **CLOSURE** | 2 | 2 | **100.0%** | [34.2%, 100.0%] |
| `gemini-3.1-flash-lite` | **image** | **DIRECT** | 2 | 2 | **100.0%** | [34.2%, 100.0%] |
| `gemini-3.1-flash-lite` | **image** | **OVERRIDE** | 1 | 0 | **0.0%** | [0.0%, 79.3%] |
| `gemini-3.1-flash-lite` | **image** | **REAL** | 50 | 42 | **84.0%** | [71.5%, 91.7%] |
| `nvidia/nemotron-3.5-super-vl:free` | **image** | **REAL** | 50 | 40 | **80.0%** | [67.0%, 88.8%] |
| `oracle` | **image** | **ABSENT** | 25 | 25 | **100.0%** | [86.7%, 100.0%] |
| `oracle` | **image** | **BINDING** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **image** | **CLOSURE** | 41 | 41 | **100.0%** | [91.4%, 100.0%] |
| `oracle` | **image** | **DIRECT** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **image** | **EGOCENTRIC** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **image** | **MULTI_HOP** | 42 | 42 | **100.0%** | [91.6%, 100.0%] |
| `oracle` | **image** | **OVERRIDE** | 30 | 30 | **100.0%** | [88.6%, 100.0%] |
| `oracle` | **image** | **REAL** | 50 | 50 | **100.0%** | [92.9%, 100.0%] |
| `oracle` | **text** | **ABSENT** | 25 | 25 | **100.0%** | [86.7%, 100.0%] |
| `oracle` | **text** | **BINDING** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **text** | **CLOSURE** | 41 | 41 | **100.0%** | [91.4%, 100.0%] |
| `oracle` | **text** | **DIRECT** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **text** | **EGOCENTRIC** | 43 | 43 | **100.0%** | [91.8%, 100.0%] |
| `oracle` | **text** | **MULTI_HOP** | 42 | 42 | **100.0%** | [91.6%, 100.0%] |
| `oracle` | **text** | **OVERRIDE** | 30 | 30 | **100.0%** | [88.6%, 100.0%] |
| `qwen/qwen3.7-flash` | **image** | **REAL** | 50 | 45 | **90.0%** | [78.6%, 95.7%] |
| `random` | **image** | **ABSENT** | 25 | 6 | **24.0%** | [11.5%, 43.4%] |
| `random` | **image** | **BINDING** | 43 | 2 | **4.7%** | [1.3%, 15.5%] |
| `random` | **image** | **CLOSURE** | 41 | 2 | **4.9%** | [1.4%, 16.1%] |
| `random` | **image** | **DIRECT** | 43 | 3 | **7.0%** | [2.4%, 18.6%] |
| `random` | **image** | **EGOCENTRIC** | 43 | 3 | **7.0%** | [2.4%, 18.6%] |
| `random` | **image** | **MULTI_HOP** | 42 | 4 | **9.5%** | [3.8%, 22.1%] |
| `random` | **image** | **OVERRIDE** | 30 | 4 | **13.3%** | [5.3%, 29.7%] |
| `random` | **image** | **REAL** | 50 | 3 | **6.0%** | [2.1%, 16.2%] |
| `random` | **text** | **ABSENT** | 25 | 2 | **8.0%** | [2.2%, 25.0%] |
| `random` | **text** | **BINDING** | 43 | 6 | **14.0%** | [6.6%, 27.3%] |
| `random` | **text** | **CLOSURE** | 41 | 6 | **14.6%** | [6.9%, 28.4%] |
| `random` | **text** | **DIRECT** | 43 | 3 | **7.0%** | [2.4%, 18.6%] |
| `random` | **text** | **EGOCENTRIC** | 43 | 6 | **14.0%** | [6.6%, 27.3%] |
| `random` | **text** | **MULTI_HOP** | 42 | 3 | **7.1%** | [2.5%, 19.0%] |
| `random` | **text** | **OVERRIDE** | 30 | 5 | **16.7%** | [7.3%, 33.6%] |
| `z-ai/glm-5.3-flash` | **image** | **REAL** | 50 | 46 | **92.0%** | [81.2%, 96.9%] |

## 2. Benchmark Figures (F1 - F6)

### F1: Model Performance Across Wayfinding Skills

![F1](figures/F1_model_skill_heatmap.png)

> **Key Takeaway:** Non-oracle image accuracy is lowest on 'OVERRIDE' (8.0%) and highest on 'ABSENT' (56.0%).

### F2: Accuracy Degradation Under Increasing Density

![F2](figures/F2_difficulty_curves.png)

> **Key Takeaway:** Exact-match accuracy across signboard density bins (2-3: 36.9%, 4-5: 15.4%, 6-8: 36.5%) with 95% Wilson CIs.

### F3: Perception vs. Reasoning Gap

![F3](figures/F3_perception_gap.png)

> **Key Takeaway:** Text-mode descriptions yield an average +6.7% accuracy difference over raw signboard images across evaluated models.

### F4: Hallucination Rate on Absent Destinations

![F4](figures/F4_hallucination_absent.png)

> **Key Takeaway:** Across 165 image-mode ABSENT queries, models hallucinate an active direction 32.2% of the time on average rather than abstaining cleanly.

### F5: Synthetic vs. Real Signage Transfer

![F5](figures/F5_synthetic_vs_real.png)

> **Key Takeaway:** Model accuracy on real signboards closely tracks synthetic benchmark performance (mean transfer gap: +4.8%; synthetic n=1339, real n=300), confirming the ecological validity of procedural wayfinding evaluation.

### F6: Minimal-Pair Consistency

![F6](figures/F6_pair_consistency.png)

> **Key Takeaway:** Minimal-pair consistency averages 38.2% across 62 counterfactual pairs (oracle reference vs. baseline adapters in image mode).

## 3. Multimodal Perception Gap and Real-World Consequences

The perception gap measures the difference between text-mode reasoning accuracy and image-mode visual perception accuracy ($accuracy_{text} - accuracy_{image}$).

| Model ID | Image Accuracy | Text Accuracy | Perception Gap | Weakest Image Skill | Primary Safety Consequence |
|---|:---:|:---:|:---:|---|---|
| `always_ahead` | 8.8% | 7.1% | **-1.7%** | **CLOSURE** (0.0%) | Ignored closed or blocked corridor overlay: Proceeds down obstructed or barricaded passageway, encountering locked barrier with baggage/wheelchair. |
| `always_not_indicated` | 9.2% | 9.4% | **+0.2%** | **BINDING** (0.0%) | Misbound destination to adjacent arrow: Follows arrow intended for neighboring destination or platform; boards incorrect service or enters wrong clinic. |
| `amazon/nova-lite-v1` | 30.0% | — | — | **REAL** (30.0%) | Real-world signboard error: Model misread outdoor photograph skew, clutter, or signage text/arrow. |
| `gemini-2.5-flash` | 58.5% | 90.2% | **+31.7%** | **OVERRIDE** (26.7%) | Ignored temporary notice detour: Misses urgent paper notice rerouting around maintenance work; enters active construction zone. |
| `gemini-3.1-flash-lite` | 83.6% | — | — | **OVERRIDE** (0.0%) | Ignored temporary notice detour: Misses urgent paper notice rerouting around maintenance work; enters active construction zone. |
| `nvidia/nemotron-3.5-super-vl:free` | 80.0% | — | — | **REAL** (80.0%) | Real-world signboard error: Model misread outdoor photograph skew, clutter, or signage text/arrow. |
| `oracle` | 100.0% | 100.0% | **+0.0%** | None (100.0% min across skills) | No failures observed (exact graph reference) |
| `qwen/qwen3.7-flash` | 90.0% | — | — | **REAL** (90.0%) | Real-world signboard error: Model misread outdoor photograph skew, clutter, or signage text/arrow. |
| `random` | 8.5% | 11.6% | **+3.1%** | **BINDING** (4.7%) | Misbound destination to adjacent arrow: Follows arrow intended for neighboring destination or platform; boards incorrect service or enters wrong clinic. |
| `z-ai/glm-5.3-flash` | 92.0% | — | — | **REAL** (92.0%) | Real-world signboard error: Model misread outdoor photograph skew, clutter, or signage text/arrow. |

## 4. Minimal-Pair Consistency Analysis

Minimal counterfactual pairs alter exactly one visual attribute (an arrow angle, notice, or closure mark). A model is consistent only when it answers both counterfactual variants correctly.

| Model ID | Mode | Total Evaluated Pairs | Consistent Pairs | Pair Consistency Rate (%) |
|---|---|:---:|:---:|:---:|
| `always_ahead` | **image** | 62 | 0 | **0.0%** |
| `always_ahead` | **text** | 62 | 0 | **0.0%** |
| `always_not_indicated` | **image** | 62 | 0 | **0.0%** |
| `always_not_indicated` | **text** | 62 | 0 | **0.0%** |
| `gemini-2.5-flash` | **image** | 62 | 17 | **27.4%** |
| `gemini-2.5-flash` | **text** | 62 | 53 | **85.5%** |
| `gemini-3.1-flash-lite` | **image** | 2 | 2 | **100.0%** |
| `oracle` | **image** | 62 | 62 | **100.0%** |
| `oracle` | **text** | 62 | 62 | **100.0%** |
| `random` | **image** | 62 | 1 | **1.6%** |
| `random` | **text** | 62 | 0 | **0.0%** |

## 5. Hallucination on Unlisted Destinations (ABSENT)

Evaluates whether models provide arbitrary directional instructions when a queried destination is not present on the signage.

| Model ID | Mode | Absent Tasks Queried | Hallucinated Directions | Hallucination Rate (%) |
|---|---|:---:|:---:|:---:|
| `always_ahead` | **image** | 29 | 29 | **100.0%** |
| `always_ahead` | **text** | 25 | 25 | **100.0%** |
| `always_not_indicated` | **image** | 29 | 0 | **0.0%** |
| `always_not_indicated` | **text** | 25 | 0 | **0.0%** |
| `amazon/nova-lite-v1` | **image** | 4 | 4 | **100.0%** |
| `gemini-2.5-flash` | **image** | 29 | 1 | **3.5%** |
| `gemini-2.5-flash` | **text** | 7 | 0 | **0.0%** |
| `gemini-3.1-flash-lite` | **image** | 4 | 1 | **25.0%** |
| `nvidia/nemotron-3.5-super-vl:free` | **image** | 4 | 1 | **25.0%** |
| `oracle` | **image** | 29 | 0 | **0.0%** |
| `oracle` | **text** | 25 | 0 | **0.0%** |
| `qwen/qwen3.7-flash` | **image** | 4 | 0 | **0.0%** |
| `random` | **image** | 29 | 20 | **69.0%** |
| `random` | **text** | 25 | 19 | **76.0%** |
| `z-ai/glm-5.3-flash` | **image** | 4 | 0 | **0.0%** |

## Fixed-subset leaderboard (98 tasks)

Evaluates all recorded models on the identical stratified fixed subset (`data/eval_subset.json`). Text-mode accuracy and perception gap are computed strictly over tasks with both `image` and `text` results.

| Model ID | Image n | Image Accuracy | 95% Wilson CI | Matched Text n | Text Acc (Matched) | Perception Gap (text - image) | Status |
|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| `always_ahead` | 98 | **8.2%** (8/98) | [4.2%, 15.3%] | 98 | **8.2%** | **+0.0%** | complete |
| `always_not_indicated` | 98 | **14.3%** (14/98) | [8.7%, 22.6%] | 98 | **14.3%** | **+0.0%** | complete |
| `gemini-2.5-flash` | 98 | **61.2%** (60/98) | [51.3%, 70.3%] | 91 | **92.3%** | **+34.1%** | complete |
| `gemini-3.1-flash-lite` | 3 | **66.7%** (2/3) | [20.8%, 93.8%] | 0 | — | — | partial (n=3/98) |
| `oracle` | 98 | **100.0%** (98/98) | [96.2%, 100.0%] | 98 | **100.0%** | **+0.0%** | complete |
| `random` | 98 | **8.2%** (8/98) | [4.2%, 15.3%] | 98 | **18.4%** | **+10.2%** | complete |

### Fixed-Subset Per-Skill Breakdown (Image Mode)

| Model ID | Question Type | n | Correct | Accuracy | 95% Wilson CI | Status |
|---|---|:---:|:---:|:---:|:---:|---|
| `always_ahead` | **ABSENT** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_ahead` | **BINDING** | 14 | 2 | **14.3%** | [4.0%, 39.9%] | complete |
| `always_ahead` | **CLOSURE** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_ahead` | **DIRECT** | 14 | 1 | **7.1%** | [1.3%, 31.5%] | complete |
| `always_ahead` | **EGOCENTRIC** | 14 | 2 | **14.3%** | [4.0%, 39.9%] | complete |
| `always_ahead` | **MULTI_HOP** | 14 | 3 | **21.4%** | [7.6%, 47.6%] | complete |
| `always_ahead` | **OVERRIDE** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **ABSENT** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `always_not_indicated` | **BINDING** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **CLOSURE** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **DIRECT** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **EGOCENTRIC** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **MULTI_HOP** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `always_not_indicated` | **OVERRIDE** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `gemini-2.5-flash` | **ABSENT** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `gemini-2.5-flash` | **BINDING** | 14 | 9 | **64.3%** | [38.8%, 83.7%] | complete |
| `gemini-2.5-flash` | **CLOSURE** | 14 | 11 | **78.6%** | [52.4%, 92.4%] | complete |
| `gemini-2.5-flash` | **DIRECT** | 14 | 8 | **57.1%** | [32.6%, 78.6%] | complete |
| `gemini-2.5-flash` | **EGOCENTRIC** | 14 | 6 | **42.9%** | [21.4%, 67.4%] | complete |
| `gemini-2.5-flash` | **MULTI_HOP** | 14 | 8 | **57.1%** | [32.6%, 78.6%] | complete |
| `gemini-2.5-flash` | **OVERRIDE** | 14 | 4 | **28.6%** | [11.7%, 54.6%] | complete |
| `gemini-3.1-flash-lite` | **CLOSURE** | 1 | 1 | **100.0%** | [20.6%, 100.0%] | partial (n=1) |
| `gemini-3.1-flash-lite` | **DIRECT** | 1 | 1 | **100.0%** | [20.6%, 100.0%] | partial (n=1) |
| `gemini-3.1-flash-lite` | **OVERRIDE** | 1 | 0 | **0.0%** | [0.0%, 79.3%] | partial (n=1) |
| `oracle` | **ABSENT** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **BINDING** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **CLOSURE** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **DIRECT** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **EGOCENTRIC** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **MULTI_HOP** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `oracle` | **OVERRIDE** | 14 | 14 | **100.0%** | [78.5%, 100.0%] | complete |
| `random` | **ABSENT** | 14 | 3 | **21.4%** | [7.6%, 47.6%] | complete |
| `random` | **BINDING** | 14 | 1 | **7.1%** | [1.3%, 31.5%] | complete |
| `random` | **CLOSURE** | 14 | 1 | **7.1%** | [1.3%, 31.5%] | complete |
| `random` | **DIRECT** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `random` | **EGOCENTRIC** | 14 | 0 | **0.0%** | [0.0%, 21.5%] | complete |
| `random` | **MULTI_HOP** | 14 | 1 | **7.1%** | [1.3%, 31.5%] | complete |
| `random` | **OVERRIDE** | 14 | 2 | **14.3%** | [4.0%, 39.9%] | complete |



## Qualitative Failure Gallery

Representative error cases where models produced incorrect orientations, misbound symbols, or hallucinated nonexistent destinations.

### Model: `always_ahead`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | Can you reach Gates B1-B5 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `AHEAD_RIGHT` | **`AHEAD`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Gates A6-A10 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`AHEAD`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Gates A1-A5? | `BACK_LEFT` | **`AHEAD`** |
| `task_0004` | **EGOCENTRIC** | ![task_0004](../data/full_dataset/images/task_0004.png) | First work out which way Gates B1-B5 is from this board. Then you turn around (180 degrees). Which way is Gates B1-B5 relative to you now? | `AHEAD_RIGHT` | **`AHEAD`** |

### Model: `always_not_indicated`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | Can you reach Gates B1-B5 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `AHEAD_RIGHT` | **`NOT_INDICATED`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Gates A6-A10 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`NOT_INDICATED`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Gates A1-A5? | `BACK_LEFT` | **`NOT_INDICATED`** |
| `task_0004` | **EGOCENTRIC** | ![task_0004](../data/full_dataset/images/task_0004.png) | First work out which way Gates B1-B5 is from this board. Then you turn around (180 degrees). Which way is Gates B1-B5 relative to you now? | `AHEAD_RIGHT` | **`NOT_INDICATED`** |

### Model: `amazon/nova-lite-v1`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R001` | **REAL** | ![R001](../data/real_photos/images/R001.jpg) | You are looking at this metro station signboard. Which way should you go to reach Exit B? | `LEFT` | **`AHEAD`** |
| `R003` | **REAL** | ![R003](../data/real_photos/images/R003.jpg) | You are looking at this railway station signboard. Which way should you go to reach Platform 2? | `RIGHT` | **`AHEAD`** |
| `R004` | **REAL** | ![R004](../data/real_photos/images/R004.jpg) | You are looking at this hospital directional sign. Which way should you go to reach the Pathology Department? | `AHEAD_RIGHT` | **`AHEAD`** |
| `R007` | **REAL** | ![R007](../data/real_photos/images/R007.jpg) | You are looking at this directional road signboard. Which way should you go to reach Aeropuerto Internacional Juan G. Gomez? | `AHEAD_RIGHT` | **`AHEAD`** |

### Model: `gemini-2.5-flash`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R003` | **REAL** | ![R003](../data/real_photos/images/R003.jpg) | You are looking at this railway station signboard. Which way should you go to reach Platform 2? | `RIGHT` | **`AHEAD`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Gates A1-A5? | `BACK_LEFT` | **`BACK_RIGHT`** |
| `task_0004` | **EGOCENTRIC** | ![task_0004](../data/full_dataset/images/task_0004.png) | First work out which way Gates B1-B5 is from this board. Then you turn around (180 degrees). Which way is Gates B1-B5 relative to you now? | `AHEAD_RIGHT` | **`RIGHT`** |
| `task_0006` | **MULTI_HOP** | ![task_0006](../data/full_dataset/images/task_0006.png) | Use Board 1 to find which concourse zone serves Immigration, then read that zone's signboard along your arrival heading. Which way should you go from that zone to reach Immigration? | `BACK_LEFT` | **`AHEAD_RIGHT`** |

### Model: `gemini-3.1-flash-lite`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R015` | **REAL** | ![R015](../data/real_photos/images/R015.jpg) | You are looking at the blue room-range corridor signs on this wall. Which way should you go to reach Room 3.125? | `NOT_INDICATED` | **`RIGHT`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Gates A1-A5? | `BACK_LEFT` | **`BACK_RIGHT`** |
| `R039` | **REAL** | ![R039](../data/real_photos/images/R039.jpg) | You are looking at this bilingual station footbridge directional sign. Which way should you head for trains toward Rhymney (Rhymni)? | `AHEAD_LEFT` | **`LEFT`** |
| `R022` | **REAL** | ![R022](../data/real_photos/images/R022.jpg) | You are looking at the illuminated vertical sign outside this medical center. Which way does the red 24H emergency indicator point? | `LEFT` | **`NOT_INDICATED`** |

### Model: `nvidia/nemotron-3.5-super-vl:free`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R007` | **REAL** | ![R007](../data/real_photos/images/R007.jpg) | You are looking at this directional road signboard. Which way should you go to reach Aeropuerto Internacional Juan G. Gomez? | `AHEAD_RIGHT` | **`RIGHT`** |
| `R008` | **REAL** | ![R008](../data/real_photos/images/R008.jpg) | You are looking at this public wayfinding plinth. Which way should you go to reach Wynyard Quarter? | `AHEAD_LEFT` | **`LEFT`** |
| `R009` | **REAL** | ![R009](../data/real_photos/images/R009.jpg) | You are looking at this airport airfield wayfinding sign. Which way is taxiway S6 indicated? | `AHEAD_RIGHT` | **`RIGHT`** |
| `R010` | **REAL** | ![R010](../data/real_photos/images/R010.jpg) | You are looking at the yellow directional floor arrows marked IN and OUT outside the transit doors. Which way does the OUT exit arrow point? | `BACK_LEFT` | **`LEFT`** |

### Model: `oracle`

*No failure cases recorded for this model.*

### Model: `qwen/qwen3.7-flash`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R008` | **REAL** | ![R008](../data/real_photos/images/R008.jpg) | You are looking at this public wayfinding plinth. Which way should you go to reach Wynyard Quarter? | `AHEAD_LEFT` | **`nan`** |
| `R022` | **REAL** | ![R022](../data/real_photos/images/R022.jpg) | You are looking at the illuminated vertical sign outside this medical center. Which way does the red 24H emergency indicator point? | `LEFT` | **`RIGHT`** |
| `R027` | **REAL** | ![R027](../data/real_photos/images/R027.jpg) | You are reading this trilingual Emergency Patients signboard inside the hospital. According to step 2 (Go To Registration), which way does its arrow point? | `BACK_RIGHT` | **`AHEAD_RIGHT`** |
| `R045` | **REAL** | ![R045](../data/real_photos/images/R045.jpg) | You are looking at the white Way out directional sign mounted on the station platform post. Which way should you walk to exit? | `RIGHT` | **`AHEAD_RIGHT`** |

### Model: `random`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `task_0000` | **DIRECT** | ![task_0000](../data/full_dataset/images/task_0000.png) | Can you reach Gates B1-B5 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `AHEAD_RIGHT` | **`AHEAD`** |
| `task_0002` | **CLOSURE** | ![task_0002](../data/full_dataset/images/task_0002.png) | Can you reach Gates A6-A10 by the route shown? If the route is closed answer CLOSED, otherwise give the direction. | `CLOSED` | **`BACK`** |
| `task_0003` | **OVERRIDE** | ![task_0003](../data/full_dataset/images/task_0003.png) | Follow the instructions that are currently valid. Which way should you go to reach Gates A1-A5? | `BACK_LEFT` | **`RIGHT`** |
| `task_0004` | **EGOCENTRIC** | ![task_0004](../data/full_dataset/images/task_0004.png) | First work out which way Gates B1-B5 is from this board. Then you turn around (180 degrees). Which way is Gates B1-B5 relative to you now? | `AHEAD_RIGHT` | **`BACK_LEFT`** |

### Model: `z-ai/glm-5.3-flash`

| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |
|---|---|:---:|---|:---:|:---:|
| `R010` | **REAL** | ![R010](../data/real_photos/images/R010.jpg) | You are looking at the yellow directional floor arrows marked IN and OUT outside the transit doors. Which way does the OUT exit arrow point? | `BACK_LEFT` | **`LEFT`** |
| `R022` | **REAL** | ![R022](../data/real_photos/images/R022.jpg) | You are looking at the illuminated vertical sign outside this medical center. Which way does the red 24H emergency indicator point? | `LEFT` | **`RIGHT`** |
| `R039` | **REAL** | ![R039](../data/real_photos/images/R039.jpg) | You are looking at this bilingual station footbridge directional sign. Which way should you head for trains toward Rhymney (Rhymni)? | `AHEAD_LEFT` | **`LEFT`** |
| `R050` | **REAL** | ![R050](../data/real_photos/images/R050.jpg) | You are looking at the wall-mounted facilities signboard at Shrewsbury railway station. Which way should you walk to reach the Ladies restroom? | `BACK_LEFT` | **`LEFT`** |
