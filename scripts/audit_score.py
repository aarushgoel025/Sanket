"""Score dual-auditor blind human audit CSVs and append results to data/human_audit.csv."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def cohens_kappa(labels_a: list[str], labels_b: list[str]) -> float:
    """Compute unweighted Cohen's kappa between two aligned categorical label lists."""
    if len(labels_a) != len(labels_b):
        raise ValueError("Auditor label lists must have equal length.")
    n = len(labels_a)
    if n == 0:
        return 0.0

    observed = sum(1 for a, b in zip(labels_a, labels_b, strict=True) if a == b) / n
    counts_a = Counter(labels_a)
    counts_b = Counter(labels_b)
    all_cats = set(counts_a) | set(counts_b)
    expected = sum((counts_a[c] / n) * (counts_b[c] / n) for c in all_cats)

    if abs(1.0 - expected) < 1e-12:
        return 1.0 if observed == 1.0 else 0.0
    return round((observed - expected) / (1.0 - expected), 4)


def _is_truthy(val: str | None) -> bool:
    return (val or "").strip().lower() in {"1", "true", "yes", "y"}


def _read_auditor_csv(path: Path) -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    with open(path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            tid = (row.get("task_id") or "").strip()
            if tid:
                rows[tid] = {
                    "answer": (row.get("answer") or "").strip().upper(),
                    "ambiguous": (row.get("ambiguous") or "").strip(),
                    "notes": (row.get("notes") or "").strip(),
                }
    return rows


def score_audit(
    auditor_a_csv: Path,
    auditor_b_csv: Path,
    audit_key_json: Path,
    human_audit_csv: Path,
) -> dict[str, object]:
    """Compute auditor accuracies, Cohen's kappa, disagreements, and append to human_audit.csv."""
    a_rows = _read_auditor_csv(auditor_a_csv)
    b_rows = _read_auditor_csv(auditor_b_csv)
    key_map: dict[str, str] = json.loads(audit_key_json.read_text(encoding="utf-8"))

    a_answered = [tid for tid, r in a_rows.items() if r["answer"]]
    b_answered = [tid for tid, r in b_rows.items() if r["answer"]]
    both_answered = [
        tid
        for tid in key_map
        if a_rows.get(tid, {}).get("answer") and b_rows.get(tid, {}).get("answer")
    ]

    a_correct = sum(1 for tid in a_answered if a_rows[tid]["answer"] == key_map.get(tid))
    b_correct = sum(1 for tid in b_answered if b_rows[tid]["answer"] == key_map.get(tid))

    kappa = cohens_kappa(
        [a_rows[tid]["answer"] for tid in both_answered],
        [b_rows[tid]["answer"] for tid in both_answered],
    )

    ambiguous_count = sum(
        1
        for tid in key_map
        if _is_truthy(a_rows.get(tid, {}).get("ambiguous"))
        or _is_truthy(b_rows.get(tid, {}).get("ambiguous"))
    )

    disagreements = [
        {
            "task_id": tid,
            "A": a_rows[tid]["answer"],
            "B": b_rows[tid]["answer"],
            "gold": key_map[tid],
        }
        for tid in both_answered
        if a_rows[tid]["answer"] != b_rows[tid]["answer"]
    ]

    # Append newly completed rows to human_audit.csv using its existing columns (task_id,status,notes)
    existing_ids: set[str] = set()
    fieldnames = ["task_id", "status", "notes"]
    if human_audit_csv.exists():
        with open(human_audit_csv, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                fieldnames = list(reader.fieldnames)
            for row in reader:
                tid = (row.get("task_id") or "").strip()
                if tid:
                    existing_ids.add(tid)

    appended = 0
    to_append: list[dict[str, str]] = []
    for tid in sorted(both_answered):
        if tid in existing_ids:
            continue
        ans_a = a_rows[tid]["answer"]
        ans_b = b_rows[tid]["answer"]
        gold = key_map[tid]
        status = "pass" if (ans_a == gold and ans_b == gold) else "fail"
        notes = f"dual-auditor A={ans_a}, B={ans_b}, gold={gold}"
        to_append.append({"task_id": tid, "status": status, "notes": notes})

    if to_append:
        write_header = not human_audit_csv.exists() or human_audit_csv.stat().st_size == 0
        with open(human_audit_csv, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if write_header:
                writer.writeheader()
            for row in to_append:
                writer.writerow(row)
                appended += 1

    return {
        "a_answered": len(a_answered),
        "a_correct": a_correct,
        "a_acc": round(a_correct / len(a_answered), 4) if a_answered else None,
        "b_answered": len(b_answered),
        "b_correct": b_correct,
        "b_acc": round(b_correct / len(b_answered), 4) if b_answered else None,
        "both_answered": len(both_answered),
        "kappa": kappa,
        "ambiguous_count": ambiguous_count,
        "disagreements": disagreements,
        "appended": appended,
    }


def main() -> int:
    audit_dir = REPO_ROOT / "data" / "audit"
    res = score_audit(
        auditor_a_csv=audit_dir / "auditor_A.csv",
        auditor_b_csv=audit_dir / "auditor_B.csv",
        audit_key_json=audit_dir / "audit_key.json",
        human_audit_csv=REPO_ROOT / "data" / "human_audit.csv",
    )
    print(f"Auditor A vs gold: {res['a_correct']}/{res['a_answered']} (acc={res['a_acc']})")
    print(f"Auditor B vs gold: {res['b_correct']}/{res['b_answered']} (acc={res['b_acc']})")
    print(f"Cohen's kappa (A vs B, n={res['both_answered']}): {res['kappa']}")
    print(f"Ambiguous flags: {res['ambiguous_count']}")
    print(f"Disagreements: {res['disagreements']}")
    print(f"Appended {res['appended']} rows to data/human_audit.csv")

    gen_stats_script = REPO_ROOT / "scripts" / "gen_stats.py"
    if gen_stats_script.exists():
        subprocess.run([sys.executable, str(gen_stats_script)], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
