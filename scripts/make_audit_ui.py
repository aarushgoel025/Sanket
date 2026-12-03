#!/usr/bin/env python3
"""Build a self-contained, keyboard-driven audit UI for Sanket.

Usage (from the repo root, standard library only):
    python scripts/make_audit_ui.py
    # then open data/audit/audit_ui.html in a browser

What it does
- Takes the task ids from data/audit/auditor_A.csv (the 42-task packet already made
  by scripts/audit_make.py). If that file is missing it falls back to the ids in
  data/audit/audit_key.json (ids only; the gold values are never read).
- Embeds ONLY: task_id, question, options, image (base64). Gold, qtype, skill_tags,
  receipt and difficulty are never written into the page.
- Labels autosave in the browser (localStorage). "Download CSV" produces
  task_id,answer,ambiguous,notes, the same columns audit_score.py expects.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import mimetypes
import sys
from pathlib import Path

DEFAULT_OPTIONS = [
    "AHEAD",
    "AHEAD_RIGHT",
    "RIGHT",
    "BACK_RIGHT",
    "BACK",
    "BACK_LEFT",
    "LEFT",
    "AHEAD_LEFT",
    "CLOSED",
    "NOT_INDICATED",
]


def read_ids(ids_csv: Path, key_json: Path) -> list[str]:
    if ids_csv.exists():
        with ids_csv.open(newline="", encoding="utf-8") as fh:
            ids = [r["task_id"].strip() for r in csv.DictReader(fh) if r.get("task_id")]
        if ids:
            return ids
    if key_json.exists():
        # ids only: the values (gold answers) are deliberately not read
        return list(json.loads(key_json.read_text(encoding="utf-8")).keys())
    sys.exit("No task ids found. Run scripts/audit_make.py first (make audit-prep).")


def load_tasks(tasks_path: Path) -> dict[str, dict]:
    tasks: dict[str, dict] = {}
    with tasks_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                obj = json.loads(line)
                tasks[obj["task_id"]] = obj
    return tasks


def resolve_image(raw: str, repo_root: Path, tasks_path: Path) -> Path | None:
    candidates = [
        repo_root / raw,
        tasks_path.parent / raw,
        tasks_path.parent / "images" / Path(raw).name,
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sanket audit</title>
<style>
  :root { --bg:#f6f7f9; --card:#fff; --ink:#15181d; --mute:#5c6573; --line:#d9dde3;
          --accent:#1f5fbf; --ok:#1d7a46; --warn:#b4540a; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#14171b; --card:#1d2127; --ink:#e8ebef; --mute:#9aa4b2; --line:#303640;
            --accent:#6aa3ff; --ok:#5cc58a; --warn:#f0a35e; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  header { display:flex; flex-wrap:wrap; gap:12px 20px; align-items:center;
           padding:12px 20px; background:var(--card); border-bottom:1px solid var(--line);
           position:sticky; top:0; z-index:5; }
  header h1 { font-size:17px; margin:0; font-weight:650; }
  .bar { flex:1 1 220px; height:8px; background:var(--line); border-radius:4px; overflow:hidden; }
  .bar > div { height:100%; background:var(--accent); width:0; }
  .count { color:var(--mute); font-size:14px; white-space:nowrap; }
  input[type=text] { font:inherit; padding:6px 9px; border:1px solid var(--line);
                     border-radius:6px; background:var(--bg); color:var(--ink); }
  button { font:inherit; padding:8px 14px; border:1px solid var(--line); border-radius:6px;
           background:var(--card); color:var(--ink); cursor:pointer; }
  button:hover { border-color:var(--accent); }
  button:focus-visible, input:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  main { display:grid; grid-template-columns:minmax(0,1.5fr) minmax(300px,1fr); gap:20px;
         padding:20px; max-width:1400px; margin:0 auto; }
  @media (max-width:900px) { main { grid-template-columns:1fr; } }
  .shot { background:var(--card); border:1px solid var(--line); border-radius:8px;
          padding:10px; text-align:center; }
  .shot img { max-width:100%; max-height:76vh; cursor:zoom-in; border-radius:4px; }
  .shot.zoom img { max-height:none; cursor:zoom-out; }
  .panel { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:16px; }
  .q { font-size:18px; margin:0 0 14px; font-weight:600; }
  .opts { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .opt { text-align:left; display:flex; gap:8px; align-items:baseline; }
  .opt kbd { color:var(--mute); font:12px ui-monospace, Menlo, Consolas, monospace; min-width:14px; }
  .opt.sel { background:var(--accent); border-color:var(--accent); color:#fff; }
  .opt.sel kbd { color:#dbe7ff; }
  .row { display:flex; gap:10px; align-items:center; margin-top:14px; flex-wrap:wrap; }
  .row input[type=text] { flex:1 1 180px; }
  .nav { display:flex; gap:8px; margin-top:16px; flex-wrap:wrap; }
  .hint { color:var(--mute); font-size:13px; margin-top:12px; }
  .done { color:var(--ok); } .flag { color:var(--warn); }
</style>
</head>
<body>
<header>
  <h1>Sanket audit</h1>
  <label>Annotator <input type="text" id="who" placeholder="A" size="6"></label>
  <div class="bar" aria-hidden="true"><div id="bar"></div></div>
  <span class="count" id="count"></span>
  <button class="primary" id="dl">Download CSV</button>
</header>
<main>
  <div class="shot" id="shot"><img id="img" alt="Signboard to label"></div>
  <section class="panel">
    <p class="count" id="pos"></p>
    <p class="q" id="q"></p>
    <div class="opts" id="opts"></div>
    <div class="row">
      <label><input type="checkbox" id="amb"> Ambiguous or unreadable (A)</label>
      <input type="text" id="notes" placeholder="Notes (optional)">
    </div>
    <div class="row"><label><input type="checkbox" id="auto" checked> Go to next task after answering</label></div>
    <div class="nav">
      <button id="prev">Back (←)</button>
      <button id="next">Next (→)</button>
      <button id="nextun">Next unanswered (N)</button>
    </div>
    <p class="hint">Keys: 1–9 and 0 pick the options in order. A toggles ambiguous.
    Label from the image only, and do not open audit_key.json while labelling.</p>
  </section>
</main>
<script>
const TASKS = __DATA__;
const KEY = "sanket_audit_v1";
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { state = {}; }
try { document.getElementById("who").value = localStorage.getItem(KEY + "_who") || ""; } catch (e) {}
let idx = 0;
const $ = (id) => document.getElementById(id);

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
}
function rec(t) { return state[t.task_id] || (state[t.task_id] = {answer: "", ambiguous: false, notes: ""}); }
function answered() { return TASKS.filter(t => (state[t.task_id] || {}).answer).length; }

function render() {
  const t = TASKS[idx], r = rec(t);
  $("img").src = t.image;
  $("q").textContent = t.question;
  $("pos").textContent = "Task " + (idx + 1) + " of " + TASKS.length +
    (r.answer ? "  •  answered" : "");
  const box = $("opts"); box.innerHTML = "";
  t.options.forEach((o, i) => {
    const b = document.createElement("button");
    b.className = "opt" + (r.answer === o ? " sel" : "");
    const k = document.createElement("kbd"); k.textContent = (i + 1) % 10;
    b.appendChild(k); b.appendChild(document.createTextNode(o));
    b.onclick = () => choose(i);
    box.appendChild(b);
  });
  $("amb").checked = !!r.ambiguous;
  $("notes").value = r.notes || "";
  const n = answered();
  $("bar").style.width = (100 * n / TASKS.length) + "%";
  $("count").textContent = n + " / " + TASKS.length + " answered";
}
function choose(i) {
  const t = TASKS[idx]; rec(t).answer = t.options[i]; save();
  if ($("auto").checked && idx < TASKS.length - 1) idx++;
  render();
}
function go(d) { idx = Math.min(TASKS.length - 1, Math.max(0, idx + d)); render(); }
function nextUn() {
  for (let k = 1; k <= TASKS.length; k++) {
    const j = (idx + k) % TASKS.length;
    if (!(state[TASKS[j].task_id] || {}).answer) { idx = j; render(); return; }
  }
  alert("All tasks answered. Download the CSV.");
}
$("prev").onclick = () => go(-1);
$("next").onclick = () => go(1);
$("nextun").onclick = nextUn;
$("amb").onchange = () => { rec(TASKS[idx]).ambiguous = $("amb").checked; save(); };
$("notes").oninput = () => { rec(TASKS[idx]).notes = $("notes").value; save(); };
$("who").oninput = () => { try { localStorage.setItem(KEY + "_who", $("who").value); } catch (e) {} };
$("shot").onclick = () => $("shot").classList.toggle("zoom");
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" && e.target.type === "text") return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (/^[0-9]$/.test(e.key)) { const i = e.key === "0" ? 9 : Number(e.key) - 1; if (i < TASKS[idx].options.length) choose(i); }
  else if (e.key === "ArrowLeft") go(-1);
  else if (e.key === "ArrowRight") go(1);
  else if (e.key === "a" || e.key === "A") { const c = $("amb"); c.checked = !c.checked; c.onchange(); }
  else if (e.key === "n" || e.key === "N") nextUn();
});
function csvCell(s) { s = String(s == null ? "" : s); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
$("dl").onclick = () => {
  const rows = [["task_id", "answer", "ambiguous", "notes"]];
  TASKS.forEach(t => { const r = state[t.task_id] || {};
    rows.push([t.task_id, r.answer || "", r.ambiguous ? "true" : "false", r.notes || ""]); });
  const text = rows.map(r => r.map(csvCell).join(",")).join("\n") + "\n";
  const who = ($("who").value || "A").replace(/[^A-Za-z0-9_-]/g, "") || "A";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], {type: "text/csv"}));
  a.download = "auditor_" + who + ".csv"; a.click();
};
render();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--tasks", default="data/full_dataset/tasks.jsonl")
    ap.add_argument("--ids", default="data/audit/auditor_A.csv")
    ap.add_argument("--key", default="data/audit/audit_key.json")
    ap.add_argument("--out", default="data/audit/audit_ui.html")
    args = ap.parse_args()

    repo_root = Path.cwd()
    tasks_path = Path(args.tasks)
    if not tasks_path.exists():
        sys.exit(f"{tasks_path} not found. Run this from the repo root.")

    ids = read_ids(Path(args.ids), Path(args.key))
    tasks = load_tasks(tasks_path)

    # Pair halves shown together can bias a labeller (the second looks like the first).
    id_set = set(ids)
    pairs = sorted(i for i in id_set if i.endswith("_b") and i[:-2] in id_set)
    if pairs:
        print(
            f"WARNING: both halves of {len(pairs)} minimal pair(s) are in the packet: {pairs[:5]}"
        )
        print("Consider re-running scripts/audit_make.py with a different seed.")

    payload, missing = [], []
    for tid in ids:
        t = tasks.get(tid)
        if t is None:
            missing.append(tid)
            continue
        img = resolve_image(t.get("image_path", ""), repo_root, tasks_path)
        if img is None:
            missing.append(tid)
            continue
        # Whitelist only: never copy gold, qtype, skill_tags, receipt or difficulty.
        payload.append(
            {
                "task_id": tid,
                "question": t["question"],
                "options": t.get("options") or DEFAULT_OPTIONS,
                "image": data_uri(img),
            }
        )
    if missing:
        sys.exit(f"Could not load these tasks or images: {missing}")

    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", blob)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} with {len(payload)} tasks ({out.stat().st_size / 1e6:.1f} MB).")


if __name__ == "__main__":
    main()
