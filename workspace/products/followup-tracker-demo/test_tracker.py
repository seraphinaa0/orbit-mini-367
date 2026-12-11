import os
from pathlib import Path
import subprocess
import sys

from openpyxl import load_workbook


PRODUCT_DIR = Path(__file__).resolve().parent
BUILD_SCRIPT = PRODUCT_DIR / "build_tracker.py"
WORKBOOK = PRODUCT_DIR / "followup_tracker_demo.xlsx"


def test_build_script_runs_and_creates_workbook():
    result = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        check=True,
        capture_output=True,
        text=True,
        cwd=PRODUCT_DIR,
        env=os.environ.copy(),
    )
    assert "Created" in result.stdout
    assert WORKBOOK.is_file()


def test_workbook_sheets_stage_validation_and_sample_rows():
    wb = load_workbook(WORKBOOK, data_only=False)
    assert wb.sheetnames == ["START HERE", "Leads", "Dashboard", "Scripts"]
    leads = wb["Leads"]
    assert leads.freeze_panes == "A2"
    assert leads.auto_filter.ref == "A1:L501"
    assert [leads.cell(1, col).value for col in range(1, 13)] == [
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
    stage_validations = [
        validation
        for validation in leads.data_validations.dataValidation
        if validation.type == "list" and "D2:D501" in str(validation.sqref)
    ]
    assert stage_validations
    assert "New lead" in stage_validations[0].formula1
    assert "Closed - no reply" in stage_validations[0].formula1
    assert all(str(leads.cell(row, 1).value).startswith("SAMPLE -") for row in range(2, 8))


def test_formulas_and_conditional_formatting():
    wb = load_workbook(WORKBOOK, data_only=False)
    leads = wb["Leads"]
    assert leads["I2"].value.startswith("=IF(")
    assert "TODAY()" in leads["I2"].value
    assert leads["J2"].value.startswith("=IF(")
    for status in ("OVERDUE", "DUE TODAY", "Due this week", "Scheduled", "Done"):
        assert status in leads["J2"].value
    conditional_ranges = {str(key.sqref) for key in leads.conditional_formatting}
    assert "J2:J501" in conditional_ranges
    assert "H2:H501" in conditional_ranges

    dashboard = wb["Dashboard"]
    formulas = [dashboard.cell(row, 2).value for row in range(4, 11)]
    assert all(isinstance(value, str) and value.startswith("=") for value in formulas)
    assert all("Leads!" in value for value in formulas)


def test_workbook_has_setup_cadence_and_script_attribution():
    wb = load_workbook(WORKBOOK, data_only=False)
    start_text = " ".join(str(cell.value or "") for row in wb["START HERE"].iter_rows() for cell in row)
    for phrase in ("Excel", "File > Import", "2-3 days", "1 week", "2 weeks", "SAMPLE -"):
        assert phrase in start_text
    scripts_text = " ".join(str(cell.value or "") for row in wb["Scripts"].iter_rows() for cell in row)
    assert "Touch 1" in scripts_text
    assert "Touch 2" in scripts_text
    assert "Touch 3" in scripts_text
    assert "[Name]" in scripts_text and "[job]" in scripts_text and "[date]" in scripts_text
    assert "Cadence distilled from freelancer/owner community threads (Dec 2026 research)" in scripts_text
    assert "$19-29" not in " ".join(str(cell.value or "") for row in wb["START HERE"].iter_rows() for cell in row)
