# Sanket Evaluation Showcase

**Primary Model:** `gemini-2.5-flash` (`n=266` synthetic `image` tasks, `prompt_version=v2`)  
**Selection Seed:** `2026`

## (a) Representative Skill Failures (`OVERRIDE`, `EGOCENTRIC`, `BINDING`)

### `task_0185` (OVERRIDE)

![task_0185](showcase/task_0185.png)

- **Image:** `showcase/task_0185.png`
- **Question:** Follow the instructions that are currently valid. Which way should you go to reach Gate 1 City Exit?
- **Gold:** `AHEAD_RIGHT` | **Model Answer:** `AHEAD`
- **Why it is hard:** A yellow temporary notice supersedes a conflicting permanent arrow across 5 entries with English hidden.

### `task_0018_b` (EGOCENTRIC)

![task_0018_b](showcase/task_0018_b.png)

- **Image:** `showcase/task_0018_b.png`
- **Question:** First work out which way Gate 2 Bus Bay is from this board. Then you turn 90 degrees to your right. Which way is Gate 2 Bus Bay relative to you now?
- **Gold:** `BACK_LEFT` | **Model Answer:** `AHEAD`
- **Why it is hard:** Requires mentally rotating the board arrow by 90° clockwise after reading 5 entries with English hidden.

### `task_0008` (BINDING)

![task_0008](showcase/task_0008.png)

- **Image:** `showcase/task_0008.png`
- **Question:** Does this board show a way to Pathology Lab? If it does, give the direction; if the board does not mention it, answer NOT_INDICATED.
- **Gold:** `BACK_LEFT` | **Model Answer:** `AHEAD_LEFT`
- **Why it is hard:** Dense 8-entry stacked/grid board with English hidden where nearby arrows can be misbound.

## (b) Minimal Pairs Where Model Predicted Identical Answers Despite Flipped Gold

### `pair_task_0043` (`BINDING`)

- **Variant A (`task_0043`):** `showcase/task_0043.png` — Gold `LEFT`, Model `LEFT`
- **Variant B (`task_0043_b`):** `showcase/task_0043_b.png` — Gold `AHEAD_LEFT`, Model `LEFT`
- **Question:** Does this board show a way to Blue Line Westbound? If it does, give the direction; if the board does not mention it, answer NOT_INDICATED.
- **Why it is hard:** Dense 7-entry stacked/grid board with multilingual labels where nearby arrows can be misbound.

### `pair_task_0083` (`MULTI_HOP`)

- **Variant A (`task_0083`):** `showcase/task_0083.png` — Gold `RIGHT`, Model `AHEAD`
- **Variant B (`task_0083_b`):** `showcase/task_0083_b.png` — Gold `BACK_RIGHT`, Model `AHEAD`
- **Question:** Use Board 1 to find which concourse zone serves Waiting Hall, then read that zone's signboard along your arrival heading. Which way should you go from that zone to reach Waiting Hall?
- **Why it is hard:** Requires chaining Board 1's zone pointer to the matching Zone Board (4 entries) with English hidden.

## (c) `ABSENT` Directional Hallucination

none found (for `gemini-2.5-flash` on synthetic `ABSENT` tasks at `prompt_version=v2`, 0/25 directional hallucinations occurred).
