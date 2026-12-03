# Human Audit Flow

1. `make audit-prep` — sample blind audit tasks into `data/audit/auditor_A.csv` (and `audit_key.json`).
2. `make audit-ui` — build `data/audit/audit_ui.html`; open it in your browser.
3. Label each task in the UI and click **Download CSV** to save as `data/audit/auditor_A.csv`.
4. `make audit-single` — score `auditor_A.csv` (or `make audit-score` for multi-annotator).

**Do not open `data/audit/audit_key.json` before completing your labelling.**
