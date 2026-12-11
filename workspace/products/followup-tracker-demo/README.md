# Follow-up-first freelancer client tracker demo

This is a lightweight, single-user spreadsheet demo for tracking prospective client conversations, next actions, and follow-up timing. The six clearly labeled `SAMPLE -` rows illustrate the formulas and status colors; they are example data, not testimonials or measured results.

## Build the workbook

From the repository root, run:

```sh
python3 workspace/products/followup-tracker-demo/build_tracker.py
```

The script uses the locally installed `openpyxl` package and writes `followup_tracker_demo.xlsx` beside itself. It requires no network access. Rerunning the script replaces the workbook and refreshes the sample dates relative to the current generation date.

## Use in Excel or Google Sheets

Open the `.xlsx` in Excel. To import it into Google Sheets, create or open a spreadsheet and select **File > Import**, then upload the workbook. Choose the import option that fits your workflow. Check formulas and formatting after import, as spreadsheet applications can differ in how they display them.

## Known limitations

- `TODAY()` recalculates when Excel or Google Sheets recalculates the workbook, commonly when it opens.
- This is a single-user file, not a shared client-management system.
- The Leads sheet has 500 prepared entry rows. The dashboard formulas scan the full columns; if you add rows beyond the prepared area, extend the sheet filter, stage validation, formulas, and conditional formatting as needed.
- Dashboard values are formula-driven and may initially display blank until a spreadsheet application recalculates the workbook.

## Internal test note

For free-tester interest testing, the internal price-test range is **$19-29**. This is a test hypothesis, not a customer-facing claim.
