"""Textual scene description generator for text-only baseline evaluation.

Converts a Scene specification into structured, deterministic textual representations
for evaluating language models without vision inputs.
"""

from sanket.graph.orientation import to_octant
from sanket.schema import BoardEntry, Scene, Venue


def _format_entry_label(entry: BoardEntry, show_en: bool) -> str:
    """Format visible scripts for an entry without leaking hidden English labels."""
    parts: list[str] = []
    if show_en or not (entry.label.hi or entry.label.regional):
        parts.append(entry.label.en)
    if entry.label.hi:
        parts.append(f"(Hindi: {entry.label.hi})")
    if entry.label.regional:
        parts.append(f"(Regional: {entry.label.regional})")
    return " ".join(parts)


def describe_scene(scene: Scene, venue: Venue) -> str:
    """Generate structured plain-text description of a signage scene."""
    scripts_lower = {s.lower() for s in scene.knobs.scripts}
    has_non_en = any(e.label.hi or e.label.regional for e in scene.entries)
    show_en = ("en" in scripts_lower) or ("latin" in scripts_lower) or not has_non_en

    if scene.board1_entries:
        lines: list[str] = [
            f"Multi-board wayfinding complex at {venue.name} (layout: {scene.knobs.template}):",
            f"Board 1 (Current Junction Directory - {scene.hop1_junction_name or 'Concourse'}):",
        ]
        for idx, entry in enumerate(scene.board1_entries, start=1):
            arrow_word = to_octant(entry.arrow_angle)
            lines.append(
                f"  Zone {idx}: {_format_entry_label(entry, show_en)}, arrow {arrow_word}, status {entry.status}."
            )
        if scene.branch_entries:
            lines.append(
                f"Branch Board ({scene.branch_board_name or 'Alternate Zone'} - arrival view):"
            )
            for idx, entry in enumerate(scene.branch_entries, start=1):
                arrow_word = to_octant(entry.arrow_angle)
                lines.append(
                    f"  Branch Entry {idx}: {_format_entry_label(entry, show_en)}, arrow {arrow_word}, status {entry.status}."
                )
        lines.append(f"Zone Board ({scene.active_board_name or 'Target Zone'} - arrival view):")
        for idx, entry in enumerate(scene.entries, start=1):
            arrow_word = to_octant(entry.arrow_angle)
            lines.append(
                f"  Entry {idx}: {_format_entry_label(entry, show_en)}, arrow {arrow_word}, status {entry.status}."
            )
        return "\n".join(lines)

    lines = [f"Signboard at {venue.name} (layout: {scene.knobs.template}):"]
    permanent_idx = 1
    for entry in scene.entries:
        arrow_word = to_octant(entry.arrow_angle)
        label_str = _format_entry_label(entry, show_en)

        if entry.source == "temporary_notice":
            lines.append(
                f"Temporary notice (yellow panel): {label_str}, arrow {arrow_word}, status {entry.status}."
            )
        else:
            lines.append(
                f"Entry {permanent_idx}: {label_str}, arrow {arrow_word}, status {entry.status}."
            )
            permanent_idx += 1

    return "\n".join(lines)


__all__ = ["describe_scene"]
