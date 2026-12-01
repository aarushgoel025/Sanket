"""Standardized answer options, ordering, and Click bearing parameter type.

Defines the fixed 10-option answer set (8 octants, CLOSED, NOT_INDICATED),
enforces invariant option ordering, and provides a Click ParamType (`BEARING`)
matching the Track 1 Harbor `pallets/click` specification.
"""

from typing import Any, ClassVar

import click

from sanket.schema import ANSWER_OPTIONS, OCTANTS, Answer


def options_for_task() -> list[str]:
    """Return the fixed wayfinding option set in standard canonical order."""
    return list(ANSWER_OPTIONS)


class BearingParamType(click.ParamType):
    """Click parameter type normalizing 45-degree octant bearings and aliases to degrees."""

    name = "bearing"

    _ALIASES: ClassVar[dict[str, int]] = {
        "ahead": 0,
        "ahead_right": 45,
        "ahead-right": 45,
        "right": 90,
        "back_right": 135,
        "back-right": 135,
        "back": 180,
        "back_left": 225,
        "back-left": 225,
        "left": 270,
        "ahead_left": 315,
        "ahead-left": 315,
    }
    _VALID_DEGREES: ClassVar[set[int]] = {0, 45, 90, 135, 180, 225, 270, 315}

    def convert(
        self,
        value: Any,
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> int:
        """Convert integer degrees, numeric strings, or octant aliases to canonical degrees."""
        if not isinstance(value, bool) and isinstance(value, int) and value in self._VALID_DEGREES:
            return value

        if isinstance(value, str):
            clean = value.strip().lower()
            if clean in self._ALIASES:
                return self._ALIASES[clean]
            try:
                num = int(clean)
                if num in self._VALID_DEGREES:
                    return num
            except ValueError:
                pass

        self.fail(
            f"{value!r} is not a valid bearing. Choose from 0, 45, 90, 135, 180, 225, 270, 315 or: "
            f"{', '.join(OCTANTS)}.",
            param,
            ctx,
        )


BEARING = getattr(click, "BEARING", BearingParamType())


__all__ = ["ANSWER_OPTIONS", "BEARING", "Answer", "BearingParamType", "options_for_task"]
