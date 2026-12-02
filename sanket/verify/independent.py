"""Independent ground-truth answer resolution [HUMAN-OWNED].

Derives an independent answer directly from the Scene entries and Task parameters
using self-contained trigonometric vector projection without importing graph/solver.py
or graph/orientation.py.
"""

import math

from sanket.schema import Answer, Octant, Scene, Task

_VECTOR_OCTANTS: tuple[tuple[int, int, Octant], ...] = (
    (0, -1, "AHEAD"),
    (1, -1, "AHEAD_RIGHT"),
    (1, 0, "RIGHT"),
    (1, 1, "BACK_RIGHT"),
    (0, 1, "BACK"),
    (-1, 1, "BACK_LEFT"),
    (-1, 0, "LEFT"),
    (-1, -1, "AHEAD_LEFT"),
)


def _independent_octant(arrow_angle_deg: float, turn_cw_deg: float | None = None) -> Octant:
    """Resolve viewer-frame direction via 2D unit-vector rotation and atan2 binning."""
    effective_cw = float(arrow_angle_deg) - float(turn_cw_deg or 0.0)
    rad = math.radians(effective_cw)
    # Screen coordinates: up is -y (0 deg), right is +x (90 deg)
    vx = math.sin(rad)
    vy = -math.cos(rad)

    best_octant: Octant = "AHEAD"
    best_dot = -2.0
    for dx, dy, name in _VECTOR_OCTANTS:
        mag = math.hypot(dx, dy)
        dot = (vx * (dx / mag)) + (vy * (dy / mag))
        if dot > best_dot:
            best_dot = dot
            best_octant = name

    if best_dot < math.cos(math.radians(22.5)):
        raise ValueError(f"Angle {arrow_angle_deg} is not aligned to a 45-degree octant")
    return best_octant


def independent_answer(scene: Scene, task: Task) -> Answer:
    """Derive ground-truth answer independently using only Scene entries and Task.

    Rules:
    - If a temporary_notice entry exists for the target, use its arrow.
    - Otherwise, use the permanent entry for the target.
    - If no entry exists for the target on the board -> 'NOT_INDICATED'.
    - If the active entry has status 'closed' -> 'CLOSED'.
    - Otherwise, compute to_octant of arrow_angle, applying task.turn_cw for EGOCENTRIC.

    Args:
        scene: Rendered scene specification with displayed entries.
        task: Benchmark task with target_dest_id and optional turn_cw.

    Returns:
        Derived Answer string.
    """
    target_id = task.target_dest_id

    target_notice = None
    target_permanent = None

    for entry in scene.entries:
        if entry.dest_id == target_id:
            if entry.source == "temporary_notice":
                target_notice = entry
            elif entry.source == "permanent":
                target_permanent = entry

    # Temporary notice overrides permanent entry
    active_entry = target_notice if target_notice is not None else target_permanent

    # Absent from signboard
    if active_entry is None:
        return "NOT_INDICATED"

    # Route marked closed
    if active_entry.status == "closed":
        return "CLOSED"

    # Directional arrow reading using standalone vector rotation (independent of orientation.py)
    return _independent_octant(active_entry.arrow_angle, task.turn_cw)


__all__ = ["independent_answer"]
