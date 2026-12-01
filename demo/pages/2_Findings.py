"""Sanket Streamlit Demo — Page 2: Benchmark Findings and Failure Gallery.

Displays empirical figures F1 to F6, multimodal perception gap analysis,
real-world physical consequences, and a qualitative failure gallery.
"""

import os
import tempfile
from pathlib import Path

# Ensure Matplotlib config directory is writable before importing matplotlib
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "sanket_mpl"))

import streamlit as st
import yaml

from demo.utils import (
    CONSEQUENCES_FILE,
    FULL_TASKS_FILE,
    REPO_ROOT,
    SAMPLE_TASKS_FILE,
)
from sanket.analysis.failure_gallery import select_curated_failures
from sanket.analysis.heatmaps import compute_figure_takeaways
from sanket.analysis.metrics import load_dataset_and_results, load_tasks_map

st.set_page_config(
    page_title="Sanket: Empirical Findings",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Empirical Findings & Failure Analysis")
st.markdown(
    "Synthesized findings from evaluating models and baseline adapters on the "
    "Sanket physical wayfinding benchmark. All figures derived strictly from verifiable ground-truth data."
)

FIGURES_DIR = REPO_ROOT / "reports" / "figures"
RESULTS_FILE = REPO_ROOT / "reports" / "results.jsonl"
SYNTH_TASKS = FULL_TASKS_FILE if FULL_TASKS_FILE.exists() else SAMPLE_TASKS_FILE
REAL_TASKS = REPO_ROOT / "data" / "real_photos" / "real_tasks.jsonl"

df_results = load_dataset_and_results(RESULTS_FILE, SYNTH_TASKS)
takeaways = compute_figure_takeaways(df_results)

# -----------------------------------------------------------------------------
# 1. Figures F1 to F6 Showcase
# -----------------------------------------------------------------------------
st.header("📈 Benchmark Visualizations (F1 – F6)")

figure_definitions = [
    {
        "id": "F1",
        "file": "F1_model_skill_heatmap.png",
        "title": "F1: Model Performance Across Wayfinding Skills",
        "alt": "Heatmap of exact accuracy across wayfinding skill types (DIRECT, BINDING, CLOSURE, OVERRIDE, EGOCENTRIC, ABSENT) for each evaluated model.",
        "takeaway": takeaways["F1"],
    },
    {
        "id": "F2",
        "file": "F2_difficulty_curves.png",
        "title": "F2: Accuracy Degradation Under Increasing Density",
        "alt": "Line chart showing accuracy across signboard destination density bins.",
        "takeaway": takeaways["F2"],
    },
    {
        "id": "F3",
        "file": "F3_perception_gap.png",
        "title": "F3: Perception vs. Reasoning Gap",
        "alt": "Grouped bar chart comparing image mode accuracy against text mode accuracy.",
        "takeaway": takeaways["F3"],
    },
    {
        "id": "F4",
        "file": "F4_hallucination_absent.png",
        "title": "F4: Hallucination Rate on Absent Destinations",
        "alt": "Bar chart showing frequency of hallucinating directional instructions when queried destination is not present on signage.",
        "takeaway": takeaways["F4"],
    },
    {
        "id": "F5",
        "file": "F5_synthetic_vs_real.png",
        "title": "F5: Synthetic vs. Real Signage Transfer",
        "alt": "Scatter plot comparing model accuracy on procedural synthetic signboards versus photographed physical real-world signs.",
        "takeaway": takeaways["F5"],
    },
    {
        "id": "F6",
        "file": "F6_pair_consistency.png",
        "title": "F6: Counterfactual Minimal-Pair Consistency",
        "alt": "Bar chart showing pair consistency rate where models answered both counterfactual variants correctly.",
        "takeaway": takeaways["F6"],
    },
]

# Display figures in 2-column layout
for idx in range(0, len(figure_definitions), 2):
    c1, c2 = st.columns(2, gap="medium")
    cols = [c1, c2]

    for c_idx in range(2):
        if idx + c_idx < len(figure_definitions):
            fig_info = figure_definitions[idx + c_idx]
            fig_path = FIGURES_DIR / fig_info["file"]

            with cols[c_idx]:
                st.subheader(fig_info["title"])
                if fig_path.exists():
                    st.image(
                        str(fig_path),
                        caption=fig_info["title"],
                        alt=fig_info["alt"],
                        use_container_width=True,
                    )
                else:
                    st.info(
                        f"Figure file `{fig_info['file']}` will appear after running `make report`."
                    )
                st.markdown(f"> **Key Takeaway:** {fig_info['takeaway']}")
                st.write("")

# -----------------------------------------------------------------------------
# 2. Perception Gap & Real-World Consequences
# -----------------------------------------------------------------------------
st.divider()
st.header("⚠️ Physical Perception Gap & Real-World Consequences")
st.markdown(
    "The **Multimodal Perception Gap** ($accuracy_{text} - accuracy_{image}$) exposes the gap between a model's "
    "latent reasoning capability and its visual symbol groundability. In safety-critical transit and healthcare "
    "environments, incorrect orientation has immediate physical consequences."
)

consequences_data = {}
if CONSEQUENCES_FILE.exists():
    try:
        consequences_data = yaml.safe_load(CONSEQUENCES_FILE.read_text(encoding="utf-8")) or {}
    except (yaml.YAMLError, OSError):
        consequences_data = {}

consequences_map = consequences_data.get("consequences", {})
if consequences_map:
    table_rows = []
    for qtype, details in consequences_map.items():
        table_rows.append(
            {
                "Wayfinding Skill": qtype,
                "Failure Summary": details.get("summary", ""),
                "Real-World Impact": details.get("impact", ""),
                "Severity": "CRITICAL" if qtype in {"CLOSURE", "OVERRIDE"} else "HIGH",
            }
        )
    st.table(table_rows)

# -----------------------------------------------------------------------------
# 3. Qualitative Failure Gallery
# -----------------------------------------------------------------------------
st.divider()
st.header("🖼️ Qualitative Failure Gallery")
st.markdown(
    "Selected representative failure cases extracted directly from `reports/results.jsonl`. "
    "Illustrates visual misbinding, unheeded closures, and directional hallucination."
)

tasks_map = load_tasks_map(SYNTH_TASKS, REAL_TASKS)
failure_cases = select_curated_failures(
    df=df_results,
    tasks_map=tasks_map,
    consequences_map=consequences_map,
    max_cases=6,
)

if not failure_cases:
    st.info("No failure cases found yet. Run `make eval` to populate evaluation results.")

for case in failure_cases:
    img_path = Path(case["image_path"])
    if not img_path.is_absolute():
        img_path = REPO_ROOT / img_path
    with st.container():
        f_col1, f_col2 = st.columns([1, 1.2], gap="medium")

        with f_col1:
            if img_path.exists():
                st.image(
                    str(img_path),
                    caption=f"{case['task_id']} ({case['qtype']} — {case['model_name']})",
                    alt=f"Failure gallery image for {case['task_id']} demonstrating {case['failure_reason']}",
                    use_container_width=True,
                )
            else:
                st.info(f"Image not found at `{case['image_path']}`.")

        with f_col2:
            st.markdown(f"### `{case['task_id']}` — {case['qtype']}")
            st.markdown(f"**Question:** {case['question']}")
            st.markdown(f"**Gold Ground Truth:** `{case['gold']}`")
            st.markdown(f"**Model Answer ({case['model_name']}):** ❌ `{case['model_pred']}`")
            st.warning(
                f"**Failure Mechanism ({case['failure_reason']}):** {case['real_world_consequence']}"
            )

        st.divider()
