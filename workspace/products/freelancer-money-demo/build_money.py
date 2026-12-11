#!/usr/bin/env python3
"""Build the offline freelancer money demo; no external services or database access."""
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "freelancer_money_demo.xlsx"
LAST_DATA_ROW = 501
NAVY, BLUE, PALE_BLUE = "183153", "DCEAF7", "F4F8FC"
WHITE, TEXT, MUTED, LINE = "FFFFFF", "233143", "536579", "D9E1EA"
RED_FILL, RED_TEXT = "FCE4E4", "9C2020"
AMBER_FILL, AMBER_TEXT, GREEN_FILL = "FFF0C2", "855B00", "E1F0E5"
MONEY = '$#,##0.00;[Red]-$#,##0.00'
CATEGORIES = ["Software", "Equipment", "Office", "Travel", "Marketing", "Professional services", "Other"]


def style_sheet_title(ws, row, start_col, end_col):
    ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    cell = ws.cell(row, start_col)
    cell.fill = PatternFill("solid", fgColor=NAVY)
    cell.font = Font(name="Aptos Display", size=18, bold=True, color=WHITE)
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 32


def text_sheet(wb, title, heading, items, active=False):
    ws = wb.active if active else wb.create_sheet(title)
    ws.title = title
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 31
    ws.column_dimensions["B"].width = 105
    style_sheet_title(ws, 1, 1, 2)
    ws["A1"] = heading
    for row, (label, copy) in zip(range(3, 3 + 3 * len(items), 3), items):
        ws.cell(row, 1, label)
        ws.cell(row, 2, copy)
        for col in (1, 2):
            cell = ws.cell(row, col)
            cell.font = Font(name="Aptos", size=11, color=NAVY if col == 1 else TEXT, bold=col == 1)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        ws.cell(row, 1).fill = PatternFill("solid", fgColor=BLUE)
        ws.row_dimensions[row].height = 76
    return ws


def table_sheet(wb, title, headers, widths):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(name="Aptos", bold=True, color=WHITE)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="medium", color=NAVY))
    ws.row_dimensions[1].height = 34
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    for row in range(2, LAST_DATA_ROW + 1):
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row, col)
            cell.font = Font(name="Aptos", color=TEXT, size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=Side(style="hair", color=LINE))
            if row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=PALE_BLUE)
        ws.row_dimensions[row].height = 31 if row <= 9 else 23
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{LAST_DATA_ROW}"
    return ws


def validate(ws, cells, kind, formula1, formula2=None, operator=None):
    dv = DataValidation(type=kind, formula1=formula1, formula2=formula2,
                        operator=operator, allow_blank=True)
    dv.showErrorMessage = True
    dv.errorStyle = "stop"
    dv.errorTitle = "Check this entry"
    dv.error = "Enter a value within the permitted range or choose a listed category."
    ws.add_data_validation(dv)
    dv.add(cells)


def invoice_formulas(row):
    r = row
    return {
        "H": f'=IF(A{r}="","",IF(G{r}<>"","Paid",IF(F{r}="","Open",IF(F{r}<TODAY(),"Overdue",IF(F{r}<=TODAY()+7,"Due soon","Open")))))',
        "I": f'=IF(OR(A{r}="",G{r}<>"",F{r}=""),"",MAX(0,TODAY()-F{r}))',
        "J": f'=IF(OR(A{r}="",G{r}<>"",K{r}>=3,F{r}=""),"",MAX(F{r}+1,IF(M{r}="",F{r}+1,M{r}+7),IF(L{r}="",0,L{r}+1)))',
    }


def build_invoices(wb):
    ws = table_sheet(wb, "Invoices", ["Invoice #", "Client", "Project", "Amount (USD)", "Issued date", "Due date", "Paid date", "Status (formula)", "Days overdue (formula)", "Next-chase date (formula)", "Chase count", "Promised date", "Last chase date"],
                     [25, 26, 29, 19, 18, 18, 18, 20, 18, 22, 15, 18, 18])
    today = date.today()
    samples = [
        ("001", "Studio North", "Brand refresh", 1200, -35, -5, today.replace(day=1), 0, None, None),
        ("002", "Cedar & Co.", "Landing page", 800, -45, -20, None, 1, None, today-timedelta(days=10)),
        ("003", "Fieldwork", "Illustrations", 450, -12, 3, None, 0, None, None),
        ("004", "Brightpath", "Site copy", 1500, -65, -40, None, 2, today+timedelta(days=5), today-timedelta(days=3)),
        ("005", "Harbor Paper", "Packaging", 600, -100, -75, None, 3, None, today-timedelta(days=8)),
        ("006", "Willow Works", "Newsletter", 950, -2, 20, None, 0, None, None),
        ("007", "Maple Studio", "Photo edits", 300, -30, 0, None, 0, None, None),
        ("008", "River Design", "Icon set", 700, -90, -60, None, 2, today-timedelta(days=2), today-timedelta(days=12)),
    ]
    for row, (num, client, project, amount, issued, due, paid, count, promised, last) in enumerate(samples, 2):
        values = [f"SAMPLE - INV-{num}", f"SAMPLE - {client}", project, amount, today+timedelta(days=issued), today+timedelta(days=due), paid, None, None, None, count, promised, last]
        for col, value in enumerate(values, 1):
            ws.cell(row, col, value)
    for row in range(2, LAST_DATA_ROW + 1):
        for col, formula in invoice_formulas(row).items():
            ws[f"{col}{row}"] = formula
        ws.cell(row, 4).number_format = MONEY
        for col in (5, 6, 7, 10, 12, 13):
            ws.cell(row, col).number_format = "mmm d, yyyy"
    validate(ws, f"K2:K{LAST_DATA_ROW}", "whole", "0", "3", "between")
    validate(ws, f"D2:D{LAST_DATA_ROW}", "decimal", "0", operator="greaterThanOrEqual")
    for col in ("E", "F", "G", "L", "M"):
        validate(ws, f"{col}2:{col}{LAST_DATA_ROW}", "date", "DATE(1900,1,1)", "DATE(9999,12,31)", "between")
    for cells in (f"H2:H{LAST_DATA_ROW}", f"F2:F{LAST_DATA_ROW}"):
        ws.conditional_formatting.add(cells, FormulaRule(formula=['$H2="Overdue"'], fill=PatternFill("solid", fgColor=RED_FILL), font=Font(color=RED_TEXT, bold=True)))
    ws.conditional_formatting.add(f"J2:J{LAST_DATA_ROW}", FormulaRule(formula=['AND(ISNUMBER($J2),$J2<=TODAY())'], fill=PatternFill("solid", fgColor=AMBER_FILL), font=Font(color=AMBER_TEXT, bold=True)))


def build_expenses(wb):
    ws = table_sheet(wb, "Expenses", ["Date", "Category", "Description", "Amount (USD)"], [18, 27, 65, 20])
    for row, (category, description, amount) in enumerate([
        ("Software", "SAMPLE - Design subscription", 35),
        ("Equipment", "SAMPLE - External drive", 89),
        ("Professional services", "SAMPLE - Portfolio review", 120),
    ], 2):
        for col, value in enumerate([date.today(), category, description, amount], 1):
            ws.cell(row, col, value)
    for row in range(2, LAST_DATA_ROW + 1):
        ws.cell(row, 1).number_format = "mmm d, yyyy"
        ws.cell(row, 4).number_format = MONEY
    validate(ws, f"B2:B{LAST_DATA_ROW}", "list", '"' + ','.join(CATEGORIES) + '"')
    validate(ws, f"D2:D{LAST_DATA_ROW}", "decimal", "0", operator="greaterThanOrEqual")
    validate(ws, f"A2:A{LAST_DATA_ROW}", "date", "DATE(1900,1,1)", "DATE(9999,12,31)", "between")


def dashboard_formulas():
    ranges = {col: f"Invoices!{col}2:{col}{LAST_DATA_ROW}" for col in "ADFGHI"}
    a, d, f, g, h, i = (ranges[col] for col in "ADFGHI")
    unpaid = f'{a},"<>",{g},"="'
    return {
        4: f'=SUMIFS({d},{a},"<>")',
        5: f'=SUMIFS({d},{a},"<>",{g},"<>")',
        6: f'=SUMIFS({d},{unpaid})',
        7: f'=COUNTIFS({a},"<>",{h},"Overdue")',
        8: f'=SUMIFS({d},{h},"Overdue")',
        9: f'=SUMIFS({d},{a},"<>",{g},">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1),{g},"<"&DATE(YEAR(TODAY()),MONTH(TODAY())+1,1))',
        12: '=B5*B11',
        15: '=IF(OR(B14="",B14=0),"",B5/B14)',
        18: f'=SUMIFS({d},{unpaid},{f},">="&TODAY())',
        19: f'=SUMIFS({d},{unpaid},{i},">=1",{i},"<=30")',
        20: f'=SUMIFS({d},{unpaid},{i},">=31",{i},"<=60")',
        21: f'=SUMIFS({d},{unpaid},{i},">60")',
        22: f'=SUMIFS({d},{unpaid},{f},"=")',
    }


def build_dashboard(wb):
    ws = wb.create_sheet("Dashboard")
    ws.sheet_view.showGridLines = False
    for col, width in [("A", 36), ("B", 25), ("C", 95)]:
        ws.column_dimensions[col].width = width
    style_sheet_title(ws, 1, 1, 3)
    ws["A1"] = "Freelancer money dashboard"
    ws.append([])
    for col, value in enumerate(["Measure / input", "USD / value", "Definition"], 1):
        ws.cell(3, col, value).fill = PatternFill("solid", fgColor=BLUE)
        ws.cell(3, col).font = Font(name="Aptos", bold=True, color=NAVY)
    metrics = {
        4: ("Total invoiced", "Identified invoices in rows 2-501; includes SAMPLE data until cleared."),
        5: ("Total paid", "Full invoice amount when Paid date is entered; partial payments are not supported."),
        6: ("Outstanding", "Identified invoices with no Paid date, including invoices missing a due date."),
        7: ("Overdue count", "Unpaid invoices with a due date before today; a promise does not change overdue status."),
        8: ("Overdue amount", "Amount of overdue invoices, including those waiting on a promise or at the chase limit."),
        9: ("Paid this month", "Paid dates from the first of the current calendar month up to, excluding, next month."),
        11: ("Tax set-aside % — INPUT", "Enter your own rate (0%-100%); blank means zero. No jurisdiction or tax calculation is provided."),
        12: ("Tax set-aside — ESTIMATE", "Paid total × your entered percentage. Estimate only, not tax advice; expenses are not deducted."),
        14: ("Hours worked — INPUT", "Enter hours for the same period as Total paid (all entered invoices); blank or zero leaves rate blank."),
        15: ("Effective hourly rate (USD/hour)", "Paid total / your entered hours; before expenses and tax."),
        18: ("Aging: current", "Unpaid amounts due today or later."),
        19: ("Aging: 1-30 days", "Unpaid amounts 1 through 30 days overdue."),
        20: ("Aging: 31-60 days", "Unpaid amounts 31 through 60 days overdue; day 60 belongs here."),
        21: ("Aging: 60+ days", "Unpaid amounts more than 60 days overdue (61 onward), so buckets do not overlap."),
        22: ("Aging: no due date", "Unpaid amounts missing a due date; these plus all four buckets reconcile to Outstanding."),
    }
    for row, (label, definition) in metrics.items():
        ws.cell(row, 1, label)
        ws.cell(row, 3, definition)
        for col in range(1, 4):
            cell = ws.cell(row, col)
            cell.font = Font(name="Aptos", color=MUTED if col == 3 else NAVY, bold=col < 3)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(bottom=Side(style="thin", color=LINE))
            if row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=PALE_BLUE)
        ws.row_dimensions[row].height = 44
    for row, formula in dashboard_formulas().items():
        ws.cell(row, 2, formula).number_format = "0" if row == 7 else MONEY
    for row in (11, 14):
        ws.cell(row, 2).fill = PatternFill("solid", fgColor=AMBER_FILL)
    ws["B11"].number_format = "0.0%"
    ws["B14"].number_format = "0.00"
    validate(ws, "B11", "decimal", "0", "1", "between")
    validate(ws, "B14", "decimal", "0", operator="greaterThanOrEqual")
    ws.freeze_panes = "A4"


def build_workbook(output=OUTPUT):
    wb = Workbook()
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True, forceFullCalc=True)
    text_sheet(wb, "START HERE", "Freelancer money system — demo", [
        ("What this file does", "A single-user invoice, expense and payment-chase overview in USD. This is not accounting software and is not accounting or tax advice. All client names and transactions are fictional SAMPLE data; no earnings or collection results are claimed."),
        ("Start using it", "Open in Excel, or in Google Sheets use File > Import and upload this workbook. Allow formulas to recalculate. There are 500 prepared rows (2-501) on Invoices and Expenses; keep entries inside those rows. Use one currency only."),
        ("Remove SAMPLE data", "Invoices: clear A2:G9 and K2:M9. Expenses: clear A2:D4. Do not delete rows; keep headers, validations, and invoice formula columns H:J. SAMPLE rows begin with SAMPLE - in Invoice # / Client or expense Description."),
        ("Add invoices and expenses", "Enter a unique Invoice #, client, project, positive amount, issued and due dates. Enter Paid date only after the invoice is fully paid. H:J are formulas: do not overwrite. Log expenses with the category dropdown. Expenses are a record only, not deducted from dashboard figures."),
        ("Status and aging", "Paid date takes priority. Unpaid dates before today are Overdue; today through seven days ahead are Due soon; later or missing due dates are Open. Days overdue never goes below zero. A promised date does not replace the contractual due date or reset aging."),
        ("Three-chase stop", "Chase count is the number already sent (0-3). After sending a manual chase, increment it and set Last chase date. Next chase is the latest of due date + 1 day, last chase + 7 days, and promised date + 1 day. A future promise therefore pauses chasing. At 3 chases, or once paid, Next-chase date stays blank. No emails are sent."),
        ("Promised dates", "Record a client's promised payment date in L. Wait through that date; chasing can resume the following day, subject to the seven-day spacing and three-chase stop. Clear or update it if the agreement changes. Dates are whole calendar dates; dates and counts must be kept accurate manually."),
        ("Dashboard inputs", "Amber cells B11 and B14 are user inputs: tax set-aside percentage and hours for the same all-invoice period as Total paid. They start blank. The tax set-aside is an estimate, not tax advice. The effective hourly rate is before expenses and tax."),
        ("Honesty and limits", "No bank sync, partial payments, credits/refunds, currency conversion, tax filing, invoice sending or automated chases. Future Paid dates will count toward Total paid: enter actual receipt dates only. Formulas have no cached results until Excel/Sheets recalculates. Check imports, dates, validations and totals before relying on them. Store client data privately."),
    ], active=True)
    build_invoices(wb)
    build_expenses(wb)
    build_dashboard(wb)
    text_sheet(wb, "Scripts", "Polite late-payment scripts", [
        ("Chase 1 — gentle nudge", "Hi [Name], a quick check on invoice [invoice #] for [project], amount [amount], due [due date]. Could you confirm it reached the right person and let me know when payment is expected? Happy to resend the invoice. Thank you."),
        ("Chase 2 — firm reminder", "Hi [Name], I am following up on the outstanding invoice [invoice #], amount [amount], due [due date]. Please confirm a payment date or tell me if there is an issue we need to resolve. If payment is already on its way, please share the date so I can update my records. Thank you."),
        ("Chase 3 — final notice", "Hi [Name], this is my final payment reminder for invoice [invoice #], amount [amount], due [due date]. Please confirm when payment will be made, or let me know about any unresolved questions. I will pause further reminders after this message. Thank you for your attention."),
        ("Respect promises / stop at 3", "Edit placeholders and verify the invoice before sending manually. Respect a promised payment date and check Next-chase date. Record each sent chase and its date. After chase 3, stop reminders and review the situation manually. These scripts make no legal claims and promise no payment outcome."),
    ])
    output = Path(output)
    wb.save(output)
    return output


if __name__ == "__main__":
    print(f"Created {build_workbook()}")
