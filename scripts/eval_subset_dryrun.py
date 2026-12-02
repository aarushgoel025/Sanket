"""Dry-run planner for the fixed evaluation subset (makes zero API calls)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanket.config import load_default_config, load_models_config
from sanket.evaluate.cache import get_cache


def main() -> int:
    subset_path = REPO_ROOT / "data" / "eval_subset.json"
    results_path = REPO_ROOT / "reports" / "results.jsonl"

    subset_ids: list[str] = json.loads(subset_path.read_text(encoding="utf-8"))
    prompt_version = load_default_config().prompt_version
    models_cfg = load_models_config()
    enabled = [m for m in models_cfg.models if m.enabled]

    recorded_keys: set[tuple[str, str, str, str]] = set()
    if results_path.exists():
        for line in results_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            recorded_keys.add(
                (
                    str(r["model_id"]),
                    str(r["task_id"]),
                    str(r["mode"]),
                    str(r["prompt_version"]),
                )
            )

    cache = get_cache()
    print(f"Fixed subset: {len(subset_ids)} tasks | prompt_version={prompt_version}\n")
    print(f"{'Model Name':18s} {'Model ID':36s} {'Mode':6s} {'Total':6s} {'Cached':7s} {'New':5s}")
    print("-" * 82)
    for prof in enabled:
        for mode in ("image", "text"):
            cached = 0
            for tid in subset_ids:
                key = (prof.model_id, tid, mode, prompt_version)
                if key in recorded_keys or cache.get(*key) is not None:
                    cached += 1
            new_calls = len(subset_ids) - cached
            print(
                f"{prof.name:18s} {prof.model_id:36s} {mode:6s} {len(subset_ids):<6d} {cached:<7d} {new_calls:<5d}"
            )

    print("\nExact CLI commands (zero-call dry-run complete):")
    for prof in enabled:
        print(
            f"  python -m sanket.cli eval --subset data/eval_subset.json --models {prof.name} --modes image --modes text"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
