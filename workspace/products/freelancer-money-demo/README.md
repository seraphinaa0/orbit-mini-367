# Freelancer money system — internal demo

An offline, single-user USD workbook for solo freelancers. **Not accounting software; not accounting or tax advice.** Fictional examples illustrate functionality, with no testimonials, earnings claims or promised collection outcomes.

## Contents

- `build_money.py`: repeatable openpyxl builder using the follow-up tracker’s navy/pale-blue palette and Aptos typography.
- `freelancer_money_demo.xlsx`: START HERE, Invoices, Expenses, Dashboard and Scripts.
- `test_money.py`: acceptance tests that open the workbook and evaluate its actual formula strings without Excel.
- `DEMO_REPORT.md`: verification and known limits.

## Build and test

Requires Python 3, openpyxl and pytest. The repository’s existing virtual environment provides these; system Python currently provides openpyxl but not pytest.

From the repository root:

```bash
PATH="$PWD/.venv/bin:$PATH"
cd workspace/products/freelancer-money-demo
python3 build_money.py
python3 -m pytest test_money.py -q
```

Run the repository suite from its root with `.venv/bin/python -m pytest -q`. Tests generate temporary workbooks and never overwrite the deliverable.

## Use

1. Open the workbook in Excel, or use Google Sheets **File > Import**. Let formulas recalculate; inspect dates, dropdowns and totals after import.
2. Read START HERE. Clear sample invoice inputs **A2:G9** and **K2:M9**, and expense inputs **A2:D4**. Keep rows, headers, and invoice formulas **H:J** intact.
3. Enter invoices in rows 2–501. Use a unique invoice number, one currency (USD), actual dates and nonnegative amounts. Mark Paid date only after full payment; blank Paid date means outstanding. Expenses have a category dropdown and remain a separate record.
4. Update Chase count (0–3), Last chase date and any Promised date manually. Next chase is the latest of due date + 1, last chase + 7 and promise + 1. A promise pauses chasing through that date but does not reset overdue status or aging. After three sent chases, stop; the date becomes blank. Scripts require manual editing and sending.
5. Enter your own tax set-aside percentage in Dashboard B11 and total hours in B14 (amber cells; initially blank). Hours must cover the same period as all entered paid invoices. Set-aside is a gross paid-total estimate, before expenses, with no tax rules applied. Rate is paid total / hours; blank or zero hours leaves it blank.

Statuses: Paid takes priority; unpaid due dates before today are Overdue, today through seven days ahead are Due soon, and later/missing due dates are Open. Current aging includes today and future due dates; 1–30 and 31–60 are inclusive; the displayed 60+ bucket means **more than 60 days (61 onward)** to avoid double counting. No-due-date amounts appear separately. All aging buckets plus no-due-date reconcile to Outstanding.

The eight SAMPLE invoices demonstrate paid, overdue, due-soon, open, promised, and three-chase-stop states. Relative dates are fixed at build time; live TODAY() formulas evolve when opened later. Sample totals at build time: invoiced $6,500; paid $1,200; outstanding $5,300; four overdue invoices totaling $3,600. These are fictional arithmetic examples, not performance metrics.

## Internal price test

Proposed **$19** test price. Brief-supplied comparison anchors: Etsy **$14.99**, itch.io **$19**, Gumroad **$29–59**. These are positioning inputs, not independently verified current offers, demand evidence or sales claims. Internal demo only; sale or posting requires user approval.

## Limits

500 prepared invoice rows and 500 expense rows. Formulas, formatting and validation ranges end at row 501; extend all together if needed. No partial payments, credits/refunds, multiple currencies, bank sync, invoice generation, automated messages, tax filing or accounting reconciliation. Expenses do not affect dashboard calculations. Paid totals trust any entered Paid date, including a future date: use actual receipt dates. Data validation assists entry but does not replace review and may be bypassed by pasted data. Formula cells are visibly labelled but not password protected. No formula caches are written by openpyxl; Excel/Sheets must calculate them. This demo has not been visually tested in Excel or imported into Google Sheets. Store real client data privately.
