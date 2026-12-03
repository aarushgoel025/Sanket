#!/usr/bin/env python3
"""Score ONE annotator's audit CSV against the key (no kappa: that needs two annotators).

Usage (repo root, standard library only):
    python scripts/audit_single_score.py data/audit/auditor_A.csv

Writes data/audit/single_annotator_report.md and prints a summary.
It does NOT modify data/human_audit.csv or any dataset file.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main() -> None:
    csv_path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/audit/auditor_A.csv")
    key_path = Path("data/audit/audit_key.json")
    key = json.loads(key_path.read_text(encoding="utf-8"))

    with csv_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    answered = [r for r in rows if (r.get("answer") or "").strip()]
    unanswered = len(rows) - len(answered)
    amb = [r for r in answered if (r.get("ambiguous") or "").strip().lower() == "true"]

    wrong = []
    correct = 0
    for r in answered:
        tid, ans = r["task_id"].strip(), r["answer"].strip()
        if tid not in key:
            continue
        if ans == key[tid]:
            correct += 1
        else:
            wrong.append((tid, ans, key[tid], (r.get("notes") or "").strip()))

    n = len(answered)
    lo, hi = wilson(correct, n)
    acc = correct / n if n else 0.0

    lines = [
        "# Single-annotator audit report",
        "",
        f"- Annotator file: `{csv_path}`",
        f"- Tasks answered: {n} (unanswered: {unanswered})",
        f"- Agreement with ground truth: {correct}/{n} = {acc:.1%} (95% Wilson CI {lo:.1%} to {hi:.1%})",
        f"- Flagged ambiguous or unreadable: {len(amb)}",
        "- Annotator: the project author (single annotator, no inter-annotator agreement)",
        "",
        "## Disagreements with the key",
        "",
    ]
    if wrong:
        lines += ["| task_id | annotator | key | notes |", "|---|---|---|---|"]
        lines += [f"| {t} | {a} | {g} | {nt} |" for t, a, g, nt in wrong]
    else:
        lines.append("None.")
    if amb:
        lines += ["", "## Ambiguous flags", ""]
        lines += [f"- {r['task_id']}: {(r.get('notes') or '').strip()}" for r in amb]
    dist = Counter(r["answer"].strip() for r in answered)
    lines += ["", "## Answer distribution (annotator)", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(dist.items())]

    out = Path("data/audit/single_annotator_report.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
