# Feature Request: Add Directional Octant Bearing Parameter Type (`BEARING`)

## Problem Context
CLI tools used in robotics, navigation, directional signage synthesis, and spatial wayfinding benchmarks (such as **Sanket**, where CLI evaluation commands filter benchmark runs via `--direction AHEAD_RIGHT` or `--direction 45`) often require accepting orientation bearings and directional heading parameters from users (e.g., `--heading AHEAD`, `--bearing 135`, `--turn BACK_RIGHT`).

Currently, developers must manually construct custom `click.Choice` types and validate degree conversions separately, which lacks support for dual input formats (integer degree multiples of 45° vs. canonical octant alias strings) and leads to inconsistent error reporting.

## Objective
Implement a built-in directional parameter type `BearingParamType` in `click.types` and expose a singleton `BEARING` alias from `click.types` and `click`.

## Requirements

### 1. Directional Octant Mapping
The parameter type must recognize the 8 canonical 45-degree octants:
- `0` / `AHEAD`
- `45` / `AHEAD_RIGHT`
- `90` / `RIGHT`
- `135` / `BACK_RIGHT`
- `180` / `BACK`
- `225` / `BACK_LEFT`
- `270` / `LEFT`
- `315` / `AHEAD_LEFT`

### 2. Input Parsing and Conversion
In `click.types.BearingParamType.convert(value, param, ctx)`:
- If `value` is already an `int` in `{0, 45, 90, 135, 180, 225, 270, 315}`, return it as `int`.
- If `value` is a string representation of an integer (e.g., `"0"`, `"90"`, `"225"`), convert to `int` and validate that it is a multiple of 45 in `[0, 315]`. Return the `int`.
- If `value` is a string matching any of the canonical aliases (case-insensitive, e.g., `"ahead"`, `"Right"`, `"back_left"`, `"AHEAD_RIGHT"`), convert and return the corresponding canonical integer degree (`0`, `90`, `225`, `45`, etc.).
- Hyphenated variants like `"ahead-right"` or `"back-left"` must also be supported and normalized to their canonical value.

### 3. Error Handling
- If an invalid string or non-multiple of 45 is passed (e.g. `"42"`, `"360"`, `"NORTHWEST"`, `"forward"`), raise `click.BadParameter`:
  ```
  f"{value!r} is not a valid bearing. Choose from 0, 45, 90, 135, 180, 225, 270, 315 or: AHEAD, AHEAD_RIGHT, RIGHT, BACK_RIGHT, BACK, BACK_LEFT, LEFT, AHEAD_LEFT."
  ```

### 4. Public API Exports
- Export `BearingParamType` and `BEARING` in `click.types.__all__`.
- Export `BEARING` in top-level `click.__all__`.
- Ensure `click.BEARING` is usable in `@click.option("--direction", type=click.BEARING)`.
