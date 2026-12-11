# Freelancer Money System

One workbook for the money side of solo freelancing: invoices, overdue
alerts, expenses, a tax set-aside estimate, and your effective hourly rate.
No subscription, no bank connection, works offline.

**Please note:** this is a personal tracking tool, not accounting software
and not accounting or tax advice. For filing and tax decisions, talk to a
qualified professional in your country.

## What's in this pack

- `freelancer_money.xlsx` — the workbook (Excel / Google Sheets)
- This README

## Quick start (about 15 minutes)

1. Open `freelancer_money.xlsx` in Excel, or import it into Google Sheets
   (File > Import > Upload). Let the formulas calculate once.
2. Read the **START HERE** sheet.
3. Clear the sample data: invoice inputs **A2:G9** and **K2:M9** on the
   Invoices sheet, expense inputs **A2:D4** on the Expenses sheet. Keep the
   headers and the formula columns **H:J** intact.
4. Enter your invoices (rows 2–501): unique invoice number, amount in USD,
   issue date, due date. Fill in the Paid date only when the money has
   actually arrived — a blank Paid date means outstanding.
5. Log expenses on the Expenses sheet as they happen.
6. On the **Dashboard**, enter your own tax set-aside percentage (cell B11)
   and your total hours for the period (cell B14). The dashboard then shows
   invoiced / paid / outstanding / overdue totals, an aging breakdown, a
   set-aside estimate, and your effective hourly rate.
7. When an invoice goes overdue, update the chase count (0–3) and last
   chase date; the sheet works out the next chase date. The **Scripts**
   sheet has three polite chase messages to edit and send yourself.
   After three chases the sheet stops suggesting dates — that's deliberate:
   it's time for a different conversation, not a fourth identical nudge.

## Good to know

- One currency (USD) and full payments only — no partial payments, credits
  or refunds in this version.
- The tax set-aside is a simple percentage of paid totals, before expenses.
  It applies no tax rules; treat it as a savings habit, not a tax figure.
- The effective rate is paid total ÷ hours, so enter hours covering the
  same period as the invoices you've marked paid.
- 500 invoice rows and 500 expense rows are prepared. If you outgrow them,
  extend formulas, dropdowns and formatting together.
- Keep the file somewhere private — it holds real client and income data.

## Support

Reply to the message that sent you this pack if anything looks off, and
tell us which sheet and cell you were looking at. If you're testing the
free version, a short note on what worked and what didn't is genuinely
useful — thank you.
