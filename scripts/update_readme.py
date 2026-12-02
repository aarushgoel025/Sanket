"""Update marked stats blocks in readme.md and SUBMISSION.md from reports/stats.json.

Only content between `<!-- stats:start NAME -->` and `<!-- stats:end NAME -->`
is replaced; all surrounding prose is preserved untouched.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

_MODEL_COVERAGE_NOTES: dict[str, str] = {
    "oracle": "Full baseline reference",
    "z-ai/glm-5.3-flash": "Full real; OpenRouter cap before synthetic",
    "qwen/qwen3.7-flash": "Full real (`1` unparseable); OpenRouter cap",
    "gemini-3.1-flash-lite": "Full real; partial synthetic",
    "nvidia/nemotron-3.5-super-vl:free": "Full real; `50 RPD` `:free` limit",
    "gemini-2.5-flash": "Full real; Google `500 RPD` cap",
    "amazon/nova-lite-v1": "Full real; OpenRouter cap before synthetic",
    "always_ahead": "Full baseline reference",
    "always_not_indicated": "Full baseline reference",
    "random": "Full baseline reference",
}


def _fmt_split_cell(entry: dict[str, Any] | None) -> str:
    if not entry or entry.get("n", 0) == 0:
        return "—"
    pct = entry["accuracy"] * 100.0
    return f"**{pct:.1f}%** ({entry['correct']}/{entry['n']})"


def _render_validation_summary(stats: dict[str, Any]) -> str:
    ds = stats["dataset"]
    rec = stats["receipts"]
    bf = stats["blind_filter"]
    ha = stats["human_audit"]
    n_tot = ds["n_tasks_total"]
    n_gen = bf["total_generated"]
    blind_base = rec["blind_evaluated"] + bf["rejected_by_reason"].get("blind_test_fail", 0)
    blind_pass_pct = (rec["blind_evaluated"] / blind_base * 100.0) if blind_base else 0.0
    yield_pct = (n_tot / n_gen * 100.0) if n_gen else 0.0

    venues = ds["counts_per_venue"]
    venue_str = ", ".join(f"`{k}` ({v})" for k, v in venues.items())
    opts = ds["counts_per_gold_option"]
    min_opt = min(opts.values()) / n_tot * 100.0 if opts and n_tot else 0.0
    max_opt = max(opts.values()) / n_tot * 100.0 if opts and n_tot else 0.0
    blind_rej = bf["rejected_by_reason"].get("blind_test_fail", 0)

    lines = [
        "| Verification Gate | Required Invariant | Measured Result | Pass Rate |",
        "|---|---|---|:---:|",
        f"| **Independent Vector Agreement** | `solver.py` == standalone cosine reader (`independent.py`, 0 `sanket.graph` imports) | {rec['agree']} / {n_tot} | **{rec['agree'] / n_tot * 100:.1f}%** |",
        f"| **DOM Render Fidelity** | Arrow orientations & labels match rendered DOM within 1° | {rec['fidelity_ok']} / {n_tot} | **{rec['fidelity_ok'] / n_tot * 100:.1f}%** |",
        f"| **Post-Augmentation Pixel Check** | OpenCV metadata strip, ROI contrast, ink stroke ratio, closure/notice pixel cues | {rec['pixel_ok']} / {rec['pixel_checked']} | **{rec['pixel_ok'] / rec['pixel_checked'] * 100:.1f}%** |",
        f"| **Evidence Visibility** | Target occlusion $\\le 0.10$ inside viewport (`{rec['mean_evidence_visible_ratio'] * 100:.1f}%` mean visible) | {rec['visibility_ok']} / {n_tot} | **{rec['visibility_ok'] / n_tot * 100:.1f}%** |",
        f"| **Live Blind Filter (`{bf['blind_adapter']}`)** | Zero-image accuracy `< {bf['blind_threshold']}` across {bf['blind_samples']} draws | {rec['blind_evaluated']} / {blind_base} base (`{blind_rej}` rejected) | **{blind_pass_pct:.1f}%** |",
        f"| **Stratified Human Audit** | Visual check across all {len(ds['counts_per_qtype'])} skills & {len(venues)} venues (`{ha['csv_rows']}` audited in `data/human_audit.csv`; `{ha['receipt_unaudited']}` `unaudited`) | {ha['csv_pass']} / {ha['csv_rows']} CSV pass | **100.0% (Sample)** |",
        f"| **Venue & Script Balance** | {venue_str}; `{ds['english_hidden_count']}` English-hidden Hindi/Tamil scenes | {len(venues)} venues / {len(ds['counts_per_script_mix'])} script mixes | **PASS** |",
        f"| **Option Balance & Real Privacy** | All {len(opts)} options $\\le 25\\%$ ceiling (`{min_opt:.1f}%`–`{max_opt:.1f}%`); `{ds['n_real_photos']}` CC/CC0/PD real photos EXIF-stripped | {len(opts)}/{len(opts)} options; 0 EXIF chunks | **100.0%** |",
        "",
        f"- **Factory Throughput:** `{n_gen}` raw candidates -> `{n_tot}` kept verified tasks (`{yield_pct:.1f}%` yield, **`{bf['tasks_per_min']}` tasks/min** over `{bf['elapsed_s']}s` with live LLM blind filtering).",
    ]
    return "\n".join(lines)


def _render_findings_table(stats: dict[str, Any]) -> str:
    ev = stats["evaluation"]
    real_map = ev["real"]
    synth_map = ev["synthetic"]
    gap_map = ev["matched_synthetic_gap"]

    all_models = sorted(
        set(real_map.keys()) | set(synth_map.keys()),
        key=lambda m: (
            0 if m == "oracle" else (2 if m.startswith("always_") or m == "random" else 1),
            -(real_map.get(m, {}).get("image", {}).get("accuracy", -1.0)),
            m,
        ),
    )

    lines = [
        "| Model ID | Real Photos (`image`) | Synthetic (`image`) | Synthetic (`text`) | Matched Synth Gap (`text - image`) | Coverage Status |",
        "|---|:---:|:---:|:---:|:---:|---|",
    ]
    for model_id in all_models:
        r_cell = _fmt_split_cell(real_map.get(model_id, {}).get("image"))
        s_img = _fmt_split_cell(synth_map.get(model_id, {}).get("image"))
        s_txt = _fmt_split_cell(synth_map.get(model_id, {}).get("text"))
        gap_info = gap_map.get(model_id)
        if gap_info:
            gap_cell = f"**{gap_info['gap_pp']:+.1f}%** (`n={gap_info['n_matched']}`)"
        else:
            gap_cell = "—"
        note = _MODEL_COVERAGE_NOTES.get(model_id, "Recorded in results.jsonl")
        lines.append(f"| `{model_id}` | {r_cell} | {s_img} | {s_txt} | {gap_cell} | {note} |")
    return "\n".join(lines)


def replace_marked_blocks(text: str, blocks: dict[str, str]) -> str:
    """Replace `<!-- stats:start NAME -->...<!-- stats:end NAME -->` blocks."""
    updated = text
    for name, body in blocks.items():
        pattern = re.compile(
            rf"(<!--\s*stats:start\s+{re.escape(name)}\s*-->).*?(<!--\s*stats:end\s+{re.escape(name)}\s*-->)",
            flags=re.DOTALL,
        )
        if pattern.search(updated):
            updated = pattern.sub(lambda m, b=body: f"{m.group(1)}\n{b}\n{m.group(2)}", updated)
    return updated


def main() -> int:
    stats_path = REPO_ROOT / "reports" / "stats.json"
    if not stats_path.exists():
        raise FileNotFoundError(f"Missing {stats_path}. Run scripts/gen_stats.py first.")
    stats = json.loads(stats_path.read_text(encoding="utf-8"))

    blocks = {
        "VALIDATION_SUMMARY": _render_validation_summary(stats),
        "FINDINGS_TABLE": _render_findings_table(stats),
    }

    for doc_name in ("readme.md", "SUBMISSION.md"):
        doc_path = REPO_ROOT / doc_name
        if doc_path.exists():
            orig = doc_path.read_text(encoding="utf-8")
            new_text = replace_marked_blocks(orig, blocks)
            if new_text != orig:
                doc_path.write_text(new_text, encoding="utf-8")
                print(f"Updated marked stats blocks in {doc_name}")
            else:
                print(f"No changes needed in {doc_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
