# Opportunity #5 demo report

Built on 2026-12-11 from `brief-demo-opp5.md` in the ORBIT goal’s hidden_files directory. Internal demo only; no external sends, posting, purchases, sales, database updates or commits.

## Deliverables

- `build_money.py` — self-contained openpyxl builder; matches the follow-up tracker's palette, Aptos fonts, striping, titles, frozen headers and filters.
- `freelancer_money_demo.xlsx` — five sheets: START HERE, Invoices, Expenses, Dashboard and Scripts.
- `test_money.py` — 16 acceptance cases without Excel.
- `README.md` — usage, regeneration, limits and $19 price test with the supplied Etsy $14.99 / itch.io $19 / Gumroad $29–59 anchors.
- `DEMO_REPORT.md` — this record.

Invoices and Expenses each have 500 prepared rows. Eight fictional SAMPLE invoices and three SAMPLE expenses demonstrate varied states. Invoice formulas calculate status, days overdue and next-chase date. Chase count is restricted to 0–3; next chase respects due date + 1, last chase + 7, and promised date + 1, and goes blank after three chases or payment. Promised dates preserve the original overdue aging. Validation errors are enabled for counts, dates, amounts, category, percentage and hours. Overdue status/due dates and actionable chase dates have conditional formatting.

Dashboard formulas reference rows 2–501 and calculate invoiced, paid, outstanding, overdue count/amount, paid this month, estimated set-aside, hourly rate and unpaid aging. The 60+ label is explicitly defined as day 61 onward; day 60 stays in 31–60. An additional no-due-date bucket reconciles unpaid invoices missing dates. Tax percentage and hours are blank user inputs. Expenses are recorded separately and are not deducted. Scripts contain three polite manual reminders without threats or fabricated legal claims.

## Verification

- `python3 build_money.py` — exit 0; workbook generated successfully. Also rebuilt successfully with the existing virtual environment.
- `python3 -m pytest test_money.py -q` with the repository `.venv/bin` on PATH — **16 passed**.
- Repository `.venv/bin/python -m pytest -q` — **44 passed, 93 subtests passed**.
- System `/usr/bin/python3` has openpyxl but lacks pytest; the existing repository virtual environment provides the required test tooling. No packages were installed.
- Tests open generated workbooks and check sheet names, all 500 formula rows, SAMPLE prefixes, validations, formatting and instructions. A small test-only formula parser evaluates actual emitted formulas for status, blank cells, promised-date behavior, chase limits, dashboard totals, zero/blank inputs, aging boundaries (including day 60/61), and December-to-January paid-month boundaries.
- Build-time sample math: $6,500 invoiced; $1,200 paid; $5,300 outstanding; 4 overdue invoices / $3,600. Current $1,700; 1–30 $800; 31–60 $2,200; 60+ $600. Fictional demonstrations only.
- `orbit.db` SHA-256 before and after: `fcf4a01f416364c271fb62c7cbe69aa29fdd9f8ebf13748adff12450cba22e1a`.
- Pre-existing edits to the competitor PDF and follow-up workbook were left untouched. No commit created.

## Known limits

Not accounting software or accounting/tax advice. Single currency (USD), full payments only, no credits/refunds, tax rules, bank sync, invoice sending or automated chasing. Dates and chase history require accurate manual entry. Paid totals trust entered Paid dates. The set-aside estimate ignores expenses; hourly rate is before expenses/tax and uses all entered paid invoices. Data validation can be bypassed by pasted entries. Formula cells are labelled, not protected. Ranges stop at row 501. Excel/Sheets must recalculate formulas; openpyxl does not cache results. Actual Excel rendering and Google Sheets import have not been tested. Sample dates are relative to build day and live status evolves over time.

## Budget / loop-log

A local budget entry is recorded at `logs/loop-log.md` in the repository. Session token usage and billed cost are not exposed by available tools, so both are marked unavailable, not zero. No paid API calls or purchases were initiated by the builder. The goal’s external loop-log was not edited because it is outside this workspace’s writable roots. Daily aggregate spend and compliance with the $300 cap cannot be independently verified from this session.
