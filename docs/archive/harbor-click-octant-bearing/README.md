# `sanket/click-octant-bearing` — Harbor v0.25.x Task Package

Containerized Harbor benchmark task built against **`pallets/click`** at verified baseline commit `2d3a933f04a9803cd58a7f72ad47826d13cf9f3d` (Click `8.1.7`).

## Connection to Sanket

Sanket's evaluation CLI (`sanket eval --direction <BEARING>`) consumes the `BearingParamType` (`BEARING`) parameter type contract directly in [`sanket/questions/options.py`](../../sanket/questions/options.py) and [`sanket/cli.py`](../../sanket/cli.py) to parse octant strings (`AHEAD_RIGHT`, `back-left`) and 45°-multiple integer azimuths (`45`, `225`) interchangeably during directional benchmark slicing.

## Package Structure & Verification

- `task.toml` — Harbor schema `1.4` metadata (`base_commit = "2d3a933f04a9803cd58a7f72ad47826d13cf9f3d"`)
- `instruction.md` — Agent feature specification for `click.BEARING` & `BearingParamType`
- `environment/Dockerfile` — Python 3.11 container cloning `pallets/click` at the pinned commit with pinned `pytest==8.3.4` and `pytest-json-ctrf==0.1.2`
- `tests/test_bearing_type.py` — 5 feature tests (`fail_to_pass` without solution, `pass_to_pass` with `solution/patch.diff`)
- `solution/patch.diff` & `solution/solve.sh` — Reference solution patch

### Commands

```bash
# Lint package against Harbor v0.25.x schema
python -m harbor lint tasks/click-octant-bearing

# Evaluate baseline vs oracle
python -m harbor run -p tasks/click-octant-bearing -a nop -k 1
python -m harbor run -p tasks/click-octant-bearing -a oracle -k 1
```
