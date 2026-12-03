"""Build a stratified blind human-audit packet under data/audit/.

Samples 42 tasks (6 per qtype, seed 2026) excluding task_ids already recorded
in data/human_audit.csv, and writes:
- data/audit/audit_sheet.html (no gold values anywhere)
- data/audit/auditor_A.csv
- data/audit/auditor_B.csv
- data/audit/audit_key.json
"""

from __future__ import annotations

import csv
import html
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanket.schema import ANSWER_OPTIONS


def _load_existing_audit_ids(audit_csv: Path) -> set[str]:
    if not audit_csv.exists():
        return set()
    ids: set[str] = set()
    with open(audit_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tid = (row.get("task_id") or "").strip()
            if tid:
                ids.add(tid)
    return ids


def generate_audit_packet(
    tasks_path: Path,
    human_audit_csv: Path,
    out_dir: Path,
    per_qtype: int = 6,
    seed: int = 2026,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Generate stratified blind audit HTML, blank auditor CSVs, and separate answer key."""
    out_dir.mkdir(parents=True, exist_ok=True)
    existing_ids = _load_existing_audit_ids(human_audit_csv)

    by_qtype: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in tasks_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        tid = str(t.get("task_id", ""))
        if tid and tid not in existing_ids:
            by_qtype[str(t.get("qtype", "UNKNOWN"))].append(t)

    rng = np.random.default_rng(seed)
    sampled: list[dict[str, Any]] = []
    seen_bases: set[str] = set()
    for qt in sorted(by_qtype.keys()):
        pool = sorted(by_qtype[qt], key=lambda x: str(x.get("task_id", "")))
        k = min(per_qtype, len(pool))
        if k > 0:
            idxs = rng.permutation(len(pool))
            chosen_idxs: list[int] = []
            for idx in idxs:
                tid = str(pool[int(idx)].get("task_id", ""))
                base = tid.removesuffix("_b")
                if base in seen_bases:
                    continue
                seen_bases.add(base)
                chosen_idxs.append(int(idx))
                if len(chosen_idxs) == k:
                    break
            for idx in sorted(chosen_idxs):
                sampled.append(pool[idx])

    sampled.sort(key=lambda x: str(x.get("task_id", "")))

    # Write separate answer key
    key_map = {str(t["task_id"]): str(t["gold"]) for t in sampled}
    (out_dir / "audit_key.json").write_text(
        json.dumps(key_map, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # Write blank auditor CSVs
    for fname in ("auditor_A.csv", "auditor_B.csv"):
        with open(out_dir / fname, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["task_id", "answer", "ambiguous", "notes"])
            writer.writeheader()
            for t in sampled:
                writer.writerow(
                    {"task_id": str(t["task_id"]), "answer": "", "ambiguous": "", "notes": ""}
                )

    # Render self-contained blind HTML sheet (zero gold values anywhere)
    options_html = " ".join(
        f'<span class="opt">{html.escape(opt)}</span>' for opt in ANSWER_OPTIONS
    )
    cards_html: list[str] = []
    for idx, t in enumerate(sampled, start=1):
        tid = str(t["task_id"])
        question_esc = html.escape(str(t["question"]))
        raw_img = Path(str(t["image_path"]))
        abs_img = raw_img if raw_img.is_absolute() else (repo_root / raw_img)
        rel_img = os.path.relpath(abs_img, out_dir).replace("\\", "/")
        cards_html.append(
            f"""<section class="card" id="item-{idx}">
  <div class="meta"><strong>#{idx}</strong> &middot; <code>{html.escape(tid)}</code></div>
  <img src="{html.escape(rel_img)}" alt="Signboard image {idx}" loading="lazy" />
  <p class="question">{question_esc}</p>
  <div class="options">{options_html}</div>
</section>"""
        )

    sheet_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Sanket Blind Human Audit Sheet</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 960px; margin: 24px auto; padding: 0 16px; color: #1e293b; background: #f8fafc; }}
  h1 {{ font-size: 20px; margin-bottom: 6px; }}
  .sub {{ font-size: 13px; color: #475569; margin-bottom: 20px; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px; margin-bottom: 20px; }}
  .meta {{ font-size: 13px; color: #334155; margin-bottom: 10px; }}
  img {{ width: 100%; height: auto; border: 1px solid #e2e8f0; border-radius: 4px; display: block; }}
  .question {{ font-size: 15px; font-weight: 600; margin: 12px 0 8px; }}
  .options {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .opt {{ font-family: monospace; font-size: 12px; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 4px; padding: 3px 7px; }}
</style>
</head>
<body>
<h1>Sanket Blind Human Audit ({len(sampled)} Tasks)</h1>
<p class="sub">Inspect each signboard independently and record your answer in <code>auditor_A.csv</code> or <code>auditor_B.csv</code>.</p>
{"".join(cards_html)}
</body>
</html>
"""
    (out_dir / "audit_sheet.html").write_text(sheet_html, encoding="utf-8")

    return {
        "sampled_count": len(sampled),
        "excluded_existing": len(existing_ids),
        "qtype_counts": {
            qt: sum(1 for t in sampled if t.get("qtype") == qt) for qt in sorted(by_qtype)
        },
    }


def main() -> int:
    summary = generate_audit_packet(
        tasks_path=REPO_ROOT / "data" / "full_dataset" / "tasks.jsonl",
        human_audit_csv=REPO_ROOT / "data" / "human_audit.csv",
        out_dir=REPO_ROOT / "data" / "audit",
    )
    print(f"Generated blind audit packet: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
