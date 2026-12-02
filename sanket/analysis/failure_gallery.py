"""Failure gallery generator for model qualitative error analysis.

Extracts representative failure cases per model, formatted as clean Markdown
tables with relative image links, question text, gold targets, and model predictions.
"""

from pathlib import Path
from typing import Any

import pandas as pd


def select_model_failures(
    df: pd.DataFrame,
    model_id: str,
    max_cases: int = 5,
    mode: str = "image",
) -> list[dict[str, Any]]:
    """Select 3 to 5 representative failure cases for a model across distinct qtypes.

    Args:
        df: Consolidated evaluation results DataFrame.
        model_id: Model identifier to inspect.
        max_cases: Maximum number of failures to return (3 to 5).
        mode: Preferred evaluation mode ('image').

    Returns:
        List of failure record dictionaries.
    """
    if df.empty:
        return []

    # Filter to model failures in specified mode
    cond = (df["model_id"] == model_id) & (~df["correct"]) & (df["mode"] == mode)
    model_failures = df[cond].copy()

    if model_failures.empty:
        # Fallback to any mode if image mode has no failures
        model_failures = df[(df["model_id"] == model_id) & (~df["correct"])].copy()

    if model_failures.empty:
        return []

    # Prioritize selecting across diverse question types
    selected_records: list[dict[str, Any]] = []
    seen_qtypes: set[str] = set()

    # Pass 1: One failure per unique question type
    for _, row in model_failures.iterrows():
        qtype = str(row.get("qtype", "UNKNOWN"))
        if qtype not in seen_qtypes:
            seen_qtypes.add(qtype)
            selected_records.append(row.to_dict())
            if len(selected_records) >= max_cases:
                break

    # Pass 2: Fill remaining up to max_cases if needed
    if len(selected_records) < max_cases:
        chosen_ids = {r["task_id"] for r in selected_records}
        for _, row in model_failures.iterrows():
            if row["task_id"] not in chosen_ids:
                selected_records.append(row.to_dict())
                if len(selected_records) >= max_cases:
                    break

    return selected_records


def generate_failure_gallery_markdown(
    df: pd.DataFrame,
    tasks_map: dict[str, dict[str, Any]] | None = None,
    reports_dir: Path | str = "reports",
    max_per_model: int = 4,
) -> str:
    """Generate Markdown gallery table displaying failure cases per model.

    Args:
        df: Consolidated evaluation results DataFrame.
        tasks_map: Optional dictionary mapping task_id to Task metadata/paths.
        reports_dir: Base directory for resolving relative image links.
        max_per_model: Number of failure examples per model (default 4).

    Returns:
        Markdown formatted string.
    """
    if df.empty:
        return "*No evaluation results available for failure gallery.*\n"

    base_dir = Path(reports_dir)
    models = sorted(df["model_id"].unique())
    lines: list[str] = [
        "## Qualitative Failure Gallery\n",
        (
            "Representative error cases where models produced incorrect orientations, "
            "misbound symbols, or hallucinated nonexistent destinations.\n"
        ),
    ]

    for model_id in models:
        failures = select_model_failures(df, model_id=model_id, max_cases=max_per_model)
        lines.append(f"### Model: `{model_id}`\n")

        if not failures:
            lines.append("*No failure cases recorded for this model.*\n")
            continue

        lines.append(
            "| Task ID | Type | Signboard Image | Question | Gold Reference | Model Answer |"
        )
        lines.append("|---|---|:---:|---|:---:|:---:|")

        for case in failures:
            tid = case.get("task_id", "")
            qtype = case.get("qtype", "DIRECT")
            gold = case.get("gold", "UNKNOWN")
            pred = case.get("parsed_answer", "None") or "Unparseable"

            # Retrieve image and question from tasks_map or case
            task_info = tasks_map.get(tid, {}) if tasks_map else {}
            question = str(
                task_info.get("question")
                or case.get("question")
                or f"Wayfinding to destination for {tid}"
            ).replace("|", "\\|")
            default_img = (
                f"data/real_photos/images/{tid}.jpg"
                if str(tid).startswith("R")
                else f"data/full_dataset/images/{tid}.png"
            )
            raw_img_path = task_info.get("image_path") or case.get("image_path") or default_img

            # Format relative image path for Markdown rendering
            try:
                rel_img_path = Path(raw_img_path).relative_to(base_dir).as_posix()
            except ValueError:
                # Fallback to standard project-relative path
                rel_img_path = (Path("..") / raw_img_path).as_posix()

            img_cell = f"![{tid}]({rel_img_path})"

            lines.append(
                f"| `{tid}` | **{qtype}** | {img_cell} | {question} | `{gold}` | **`{pred}`** |"
            )

        lines.append("")

    return "\n".join(lines)


def _default_consequence(qtype: str, consequences_map: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Resolve consequence summary, impact, and severity for a question type."""
    q_upper = str(qtype).upper()
    c_entry = consequences_map.get(q_upper, {})
    if q_upper == "REAL":
        summary = "Real-World Signage Misread"
        impact = (
            "Misreading live public signage causes wrong turns, missed services, or safety hazards."
        )
    else:
        summary = str(c_entry.get("summary") or f"{q_upper} Wayfinding Failure")
        impact = str(
            c_entry.get("impact")
            or "Traveller receives an incorrect orientation and risks taking the wrong route."
        )

    if q_upper in {"CLOSURE", "OVERRIDE"}:
        severity = "CRITICAL"
    elif q_upper in {"BINDING", "EGOCENTRIC", "MULTI_HOP", "REAL"}:
        severity = "HIGH"
    else:
        severity = "MEDIUM"

    return {"summary": summary, "impact": impact, "severity": severity}


def select_curated_failures(
    df: pd.DataFrame,
    tasks_map: dict[str, dict[str, Any]] | None = None,
    consequences_map: dict[str, dict[str, Any]] | None = None,
    max_cases: int = 6,
) -> list[dict[str, Any]]:
    """Select representative failure cases across diverse skills directly from results.

    Prioritizes failures from live external VLMs when present; otherwise draws
    deterministic baseline failures (preferring always_ahead over random so semantic
    failure modes like CLOSURE, OVERRIDE, BINDING, and ABSENT are clearly illustrated).
    """
    from sanket.analysis.metrics import is_baseline_model

    if df.empty or "correct" not in df.columns:
        return []

    mode_mask = (df["mode"] == "image") if "mode" in df.columns else True
    failures_df = df[(~df["correct"]) & mode_mask].copy()
    if failures_df.empty:
        failures_df = df[~df["correct"]].copy()
    if failures_df.empty:
        return []

    c_map = consequences_map or {}
    t_map = tasks_map or {}

    all_models = list(dict.fromkeys(failures_df["model_id"].astype(str).tolist()))
    live_models = [m for m in all_models if not is_baseline_model(m)]
    preferred_baselines = [
        m for m in ("always_ahead", "random", "always_not_indicated") if m in all_models
    ]
    other_baselines = [
        m for m in all_models if m not in live_models and m not in preferred_baselines
    ]
    candidate_models = live_models or (preferred_baselines + other_baselines)

    # Gather candidate rows ordered to cover distinct question types across models
    picked_rows: list[dict[str, Any]] = []
    seen_qtypes: set[str] = set()
    seen_keys: set[tuple[str, str]] = set()

    for model_id in candidate_models:
        for row in select_model_failures(failures_df, model_id=model_id, max_cases=max_cases):
            qt = str(row.get("qtype", "DIRECT"))
            tid = str(row.get("task_id", ""))
            if qt not in seen_qtypes and (model_id, tid) not in seen_keys:
                seen_qtypes.add(qt)
                seen_keys.add((model_id, tid))
                picked_rows.append(row)
                if len(picked_rows) >= max_cases:
                    break
        if len(picked_rows) >= max_cases:
            break

    if len(picked_rows) < max_cases:
        for model_id in candidate_models:
            for row in select_model_failures(failures_df, model_id=model_id, max_cases=max_cases):
                tid = str(row.get("task_id", ""))
                if (model_id, tid) not in seen_keys:
                    seen_keys.add((model_id, tid))
                    picked_rows.append(row)
                    if len(picked_rows) >= max_cases:
                        break
            if len(picked_rows) >= max_cases:
                break

    formatted: list[dict[str, Any]] = []
    for case in picked_rows:
        tid = str(case.get("task_id", ""))
        qt = str(case.get("qtype", "DIRECT"))
        gold = str(case.get("gold", "UNKNOWN"))
        raw_pred = case.get("parsed_answer")
        pred = "UNPARSEABLE" if raw_pred is None or pd.isna(raw_pred) else str(raw_pred)
        model_id = str(case.get("model_id", ""))
        mode = str(case.get("mode", "image"))
        task_info = t_map.get(tid, {})
        default_img = (
            f"data/real_photos/images/{tid}.jpg"
            if tid.startswith("R")
            else f"data/full_dataset/images/{tid}.png"
        )
        c_meta = _default_consequence(qt, c_map)
        formatted.append(
            {
                "task_id": tid,
                "qtype": qt,
                "image_path": str(
                    task_info.get("image_path") or case.get("image_path") or default_img
                ),
                "question": str(
                    task_info.get("question")
                    or case.get("question")
                    or f"Wayfinding query for {tid}"
                ),
                "gold": gold,
                "model_pred": pred,
                "model_name": model_id,
                "mode": mode,
                "failure_reason": c_meta["summary"],
                "explanation": (
                    f"Adapter '{model_id}' ({mode} mode) predicted {pred} on {qt} task {tid}, "
                    f"missing verified reference {gold}."
                ),
                "severity": c_meta["severity"],
                "real_world_consequence": c_meta["impact"],
            }
        )

    return formatted


__all__ = [
    "generate_failure_gallery_markdown",
    "select_curated_failures",
    "select_model_failures",
]
