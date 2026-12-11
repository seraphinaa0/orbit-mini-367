#!/usr/bin/env python3
"""Build the offline follow-up-first freelancer tracker demo workbook."""

from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.properties import CalcProperties


HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "followup_tracker_demo.xlsx"
LAST_DATA_ROW = 501  # 500 ready-to-use lead rows, including sample space.
STAGES = [
    "New lead",
    "Quote sent",
    "In conversation",
    "Won",
    "Lost",
    "Closed - no reply",
]

NAVY = "183153"
BLUE = "DCEAF7"
PALE_BLUE = "F4F8FC"
WHITE = "FFFFFF"
TEXT = "233143"
MUTED = "536579"
RED_FILL = "FCE4E4"
RED_TEXT = "9C2020"
AMBER_FILL = "FFF0C2"
AMBER_TEXT = "855B00"
GREEN_FILL = "E1F0E5"
LINE = "D9E1EA"


def style_sheet_title(ws, row: int, start_col: int, end_col: int) -> None:
    ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    cell = ws.cell(row=row, column=start_col)
    cell.fill = PatternFill("solid", fgColor=NAVY)
    cell.font = Font(name="Aptos Display", size=18, bold=True, color=WHITE)
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 32


def build_start_here(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "START HERE"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 105
    style_sheet_title(ws, 1, 1, 2)
    ws["A1"] = "Freelancer follow-up tracker"

    sections = [
        (3, "What this file does", "A simple, single-user way to keep track of prospective client conversations and the next follow-up."),
        (5, "Start using it", "Open the .xlsx in Excel. To use Google Sheets, go to File > Import, upload this workbook, and choose whether to create a new spreadsheet or replace one."),
        (7, "Add a lead", "On Leads, enter a lead and choose a Stage from the drop-down. After each conversation, update Last touch date and Last conversation note, then enter the Next action and Next action date."),
        (9, "Suggested follow-up cadence", "Touch 1: about 2-3 days after sending your quote or starting the conversation. Touch 2: around 1 week. Touch 3: a polite close-out at about 2 weeks. Adjust the timing to fit the client and your work."),
        (11, "Read the follow-up status", "Days until due counts down to Next action date. Follow-up status marks past dates OVERDUE, today's dates DUE TODAY, dates in the next seven days Due this week, and later dates Scheduled. Won, Lost, and Closed - no reply leads show Done."),
        (13, "Remove the sample data", "The first six leads start with SAMPLE -. Select and delete rows 2-7 on Leads before entering real prospects. Keep row 1 and the formulas in the Days until due and Follow-up status columns."),
        (15, "Keep the dashboard current", "Dashboard totals are formulas based on the Leads sheet. Excel or Google Sheets may recalculate them when the workbook opens; this file does not contain live data."),
        (17, "Protect client information", "This is a local demo workbook. Store it somewhere appropriate for your client records and share it only with people who should see those details."),
    ]
    for row, heading, copy in sections:
        ws.cell(row, 1, heading)
        ws.cell(row, 1).font = Font(bold=True, color=NAVY, size=11)
        ws.cell(row, 1).fill = PatternFill("solid", fgColor=BLUE)
        ws.cell(row, 1).alignment = Alignment(vertical="top", wrap_text=True)
        ws.cell(row, 2, copy)
        ws.cell(row, 2).font = Font(color=TEXT, size=11)
        ws.cell(row, 2).alignment = Alignment(vertical="top", wrap_text=True)
        ws.row_dimensions[row].height = 43 if row not in (5, 9, 11, 13, 15) else 54


def build_leads(wb: Workbook) -> None:
    ws = wb.create_sheet("Leads")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"
    headers = [
        "Lead name",
        "Contact / channel",
        "Source",
        "Stage",
        "Quote value (USD)",
        "Last touch date",
        "Next action",
        "Next action date",
        "Days until due",
        "Follow-up status",
        "Touch #",
        "Last conversation note",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(bold=True, color=WHITE)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="medium", color=NAVY))
    ws.row_dimensions[1].height = 34

    widths = [25, 27, 20, 23, 19, 17, 31, 18, 16, 20, 12, 46]
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + col)].width = width

    today = date.today()
    sample_rows = [
        ["SAMPLE - Studio North", "Email", "Referral", "New lead", 450, today - timedelta(days=5), "Check they received the estimate", today - timedelta(days=2), None, None, 1, "Sample entry: estimate sent; no reply recorded yet."],
        ["SAMPLE - Cedar & Co.", "Email", "Website inquiry", "Quote sent", 800, today - timedelta(days=3), "Confirm the estimate arrived", today, None, None, 1, "Sample entry: estimate sent; confirm it reached the right person."],
        ["SAMPLE - Fieldwork Design", "LinkedIn", "Referral", "In conversation", 1200, today - timedelta(days=3), "Share one useful project idea", today + timedelta(days=4), None, None, 2, "Sample entry: prospect asked about the next project step."],
        ["SAMPLE - Brightpath", "Email", "Networking", "Quote sent", 650, today - timedelta(days=1), "Send a short, helpful follow-up", today + timedelta(days=10), None, None, 1, "Sample entry: quote is awaiting a response."],
        ["SAMPLE - Harbor Paper", "Email", "Referral", "Won", 950, today - timedelta(days=4), "Mark the project kickoff", today - timedelta(days=1), None, None, 1, "Sample entry: project accepted; follow-up is complete."],
        ["SAMPLE - Willow Works", "Email", "Website inquiry", "Closed - no reply", 500, today - timedelta(days=14), "Send a courteous close-out", today + timedelta(days=1), None, None, 3, "Sample entry: final check-in sent; record any reply here."],
    ]
    for row in sample_rows:
        ws.append(row)

    for row_num in range(2, LAST_DATA_ROW + 1):
        ws.cell(row_num, 9, f'=IF(H{row_num}="","",H{row_num}-TODAY())')
        ws.cell(
            row_num,
            10,
            f'=IF(OR(D{row_num}="Won",D{row_num}="Lost",D{row_num}="Closed - no reply"),"Done",IF(H{row_num}="","",IF(H{row_num}<TODAY(),"OVERDUE",IF(H{row_num}=TODAY(),"DUE TODAY",IF(H{row_num}<=TODAY()+7,"Due this week","Scheduled")))))',
        )
        ws.cell(row_num, 5).number_format = '$#,##0.00;[Red]-$#,##0.00'
        ws.cell(row_num, 6).number_format = "mmm d, yyyy"
        ws.cell(row_num, 8).number_format = "mmm d, yyyy"
        ws.cell(row_num, 11).number_format = "0"
        for col in range(1, 13):
            cell = ws.cell(row_num, col)
            cell.alignment = Alignment(vertical="top", wrap_text=col in (1, 2, 3, 7, 10, 12))
            cell.border = Border(bottom=Side(style="hair", color=LINE))
            if row_num % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=PALE_BLUE)
        ws.row_dimensions[row_num].height = 31 if row_num <= 7 else 23

    stage_validation = DataValidation(type="list", formula1='"' + ",".join(STAGES) + '"', allow_blank=True)
    stage_validation.error = "Choose a stage from the list."
    stage_validation.errorTitle = "Select a listed stage"
    stage_validation.prompt = "Choose the lead's current stage."
    stage_validation.promptTitle = "Lead stage"
    ws.add_data_validation(stage_validation)
    stage_validation.add(f"D2:D{LAST_DATA_ROW}")

    touch_validation = DataValidation(type="whole", operator="between", formula1="1", formula2="3", allow_blank=True)
    touch_validation.error = "Touch number must be 1, 2, or 3."
    touch_validation.errorTitle = "Touch number"
    ws.add_data_validation(touch_validation)
    touch_validation.add(f"K2:K{LAST_DATA_ROW}")

    overdue_fill = PatternFill("solid", fgColor=RED_FILL)
    overdue_font = Font(color=RED_TEXT, bold=True)
    due_fill = PatternFill("solid", fgColor=AMBER_FILL)
    due_font = Font(color=AMBER_TEXT, bold=True)
    status_range = f"J2:J{LAST_DATA_ROW}"
    date_range = f"H2:H{LAST_DATA_ROW}"
    ws.conditional_formatting.add(status_range, FormulaRule(formula=['$J2="OVERDUE"'], fill=overdue_fill, font=overdue_font))
    ws.conditional_formatting.add(status_range, FormulaRule(formula=['$J2="DUE TODAY"'], fill=due_fill, font=due_font))
    ws.conditional_formatting.add(date_range, FormulaRule(formula=['$J2="OVERDUE"'], fill=overdue_fill))
    ws.conditional_formatting.add(date_range, FormulaRule(formula=['$J2="DUE TODAY"'], fill=due_fill))
    ws.auto_filter.ref = f"A1:L{LAST_DATA_ROW}"


def build_dashboard(wb: Workbook) -> None:
    ws = wb.create_sheet("Dashboard")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 75
    style_sheet_title(ws, 1, 1, 3)
    ws["A1"] = "Lead follow-up dashboard"
    ws["A3"] = "Measure"
    ws["B3"] = "Current total"
    ws["C3"] = "Definition"
    for cell in ws[3]:
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.font = Font(bold=True, color=NAVY)

    metrics = [
        ("Open leads", '=COUNTIFS(Leads!D:D,"New lead")+COUNTIFS(Leads!D:D,"Quote sent")+COUNTIFS(Leads!D:D,"In conversation")', "Leads in New lead, Quote sent, or In conversation."),
        ("Overdue follow-ups", '=COUNTIFS(Leads!J:J,"OVERDUE")', "Open follow-ups with a next action date before today."),
        ("Due today", '=COUNTIFS(Leads!J:J,"DUE TODAY")', "Open follow-ups scheduled for today."),
        ("Due this week", '=COUNTIFS(Leads!J:J,"Due this week")', "Open follow-ups scheduled in the next seven days, excluding today."),
        ("Pipeline value of open quotes (USD)", '=SUMIFS(Leads!E:E,Leads!D:D,"Quote sent")+SUMIFS(Leads!E:E,Leads!D:D,"In conversation")', "Quote values in Quote sent or In conversation stages; this is not revenue."),
        ("Won count", '=COUNTIFS(Leads!D:D,"Won")', "Leads marked Won."),
        ("Win rate", '=IFERROR(COUNTIFS(Leads!D:D,"Won")/(COUNTIFS(Leads!D:D,"Won")+COUNTIFS(Leads!D:D,"Lost")),0)', "Won divided by Won plus Lost; Closed - no reply is excluded."),
    ]
    for row, (label, formula, definition) in enumerate(metrics, start=4):
        ws.cell(row, 1, label)
        ws.cell(row, 2, formula)
        ws.cell(row, 3, definition)
        ws.cell(row, 1).font = Font(bold=True, color=NAVY)
        ws.cell(row, 2).font = Font(bold=True, color=TEXT, size=12)
        ws.cell(row, 3).font = Font(color=MUTED)
        for col in range(1, 4):
            cell = ws.cell(row, col)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(bottom=Side(style="thin", color=LINE))
            if row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=PALE_BLUE)
        ws.row_dimensions[row].height = 31
    ws["B8"].number_format = '$#,##0.00;[Red]-$#,##0.00'
    ws["B10"].number_format = "0.0%"
    ws.freeze_panes = "A4"


def build_scripts(wb: Workbook) -> None:
    ws = wb.create_sheet("Scripts")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 31
    ws.column_dimensions["B"].width = 105
    style_sheet_title(ws, 1, 1, 2)
    ws["A1"] = "Follow-up scripts"

    items = [
        (3, "Touch 1 — confirm arrival", "Hi [Name], I’m checking that my quote for [job] reached you. I sent it on [date]. If you have questions or would like to talk through the next step, I’m happy to help."),
        (6, "Touch 2 — add something useful", "Hi [Name], one thought that may help with [job]: I can make the next step easier by keeping the first pass focused on the part you said mattered most. Would you like me to outline that approach?"),
        (9, "Touch 3 — polite close-out", "Hi [Name], I’ll close the loop on [job] for now so I don’t crowd your inbox. If the timing changes, reply whenever it’s useful and we can pick it up. I last checked in on [date]."),
    ]
    for row, title, copy in items:
        ws.cell(row, 1, title)
        ws.cell(row, 1).font = Font(bold=True, color=NAVY)
        ws.cell(row, 1).fill = PatternFill("solid", fgColor=BLUE)
        ws.cell(row, 1).alignment = Alignment(vertical="top", wrap_text=True)
        ws.cell(row, 2, copy)
        ws.cell(row, 2).font = Font(color=TEXT)
        ws.cell(row, 2).alignment = Alignment(vertical="top", wrap_text=True)
        ws.row_dimensions[row].height = 64

    ws["A12"] = "Last conversation note"
    ws["A12"].font = Font(bold=True, color=NAVY)
    ws["A12"].fill = PatternFill("solid", fgColor=BLUE)
    ws["A12"].alignment = Alignment(vertical="top", wrap_text=True)
    ws["B12"] = "Keep it short and factual: what the prospect asked for, what you agreed to send or do, any timing they mentioned, and the useful context you will need for the next contact. Avoid sensitive details you do not need."
    ws["B12"].font = Font(color=TEXT)
    ws["B12"].alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[12].height = 58
    ws.merge_cells("A14:B14")
    ws["A14"] = "Cadence distilled from freelancer/owner community threads (Dec 2026 research)"
    ws["A14"].font = Font(italic=True, color=MUTED, size=10)
    ws["A14"].alignment = Alignment(wrap_text=True)


def build_workbook() -> Path:
    wb = Workbook()
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True, forceFullCalc=True)
    build_start_here(wb)
    build_leads(wb)
    build_dashboard(wb)
    build_scripts(wb)
    wb.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(f"Created {build_workbook()}")
