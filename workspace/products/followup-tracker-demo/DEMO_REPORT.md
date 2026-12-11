# Demo build report

## Files created

- `build_tracker.py` — offline, repeatable openpyxl workbook generator.
- `followup_tracker_demo.xlsx` — generated tracker with START HERE, Leads, Dashboard, and Scripts sheets.
- `README.md` — regeneration and import guidance, limitations, and internal price-test note.
- `test_tracker.py` — workbook build and acceptance checks.

## Design choices

- Six example leads are prefixed `SAMPLE -`; their touch dates are generated relative to the build date. The examples show overdue, due-today, future, won, and closed statuses without adding testimonial or performance claims.
- Leads has 500 prepared entry rows, a stage drop-down, frozen header, filters, date and currency formats, and formula-driven due/status columns. Overdue and due-today conditions highlight both the status and due-date cells.
- Dashboard counts and values are formulas over Leads. The win-rate definition is Won divided by Won plus Lost; Closed - no reply is excluded, and pipeline value includes Quote sent and In conversation leads.
- Workbook formulas are set to recalculate on open. The cadence attribution appears on Scripts as requested; the internal $19-29 price-test range appears only in the README.

## Test results

Verified by Muse on 2026-12-11 after the loop run timed out post-build: `pytest test_tracker.py` → 4 passed. Workbook opens with sheets START HERE, Leads (501 rows), Dashboard, Scripts. Registered in orbit.db as product for opportunity #4, status DEMO, qa_status PENDING (Auditor pass still required before any sale).
