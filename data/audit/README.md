# Sanket Blind Human Audit Instructions

1. Open `audit_sheet.html` in your browser and inspect each signboard independently.
2. Do not discuss tasks or compare answers with the other auditor until both CSVs are submitted.
3. Record one of the 10 canonical options in `answer` (`auditor_A.csv` or `auditor_B.csv`).
4. Set `ambiguous` to `1` (or `yes`) if the sign is unreadable or genuinely ambiguous; leave `0` otherwise.
5. Never open `audit_key.json` while labelling; run `make audit-score` only after both auditors finish.
