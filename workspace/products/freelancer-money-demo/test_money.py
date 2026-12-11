"""Acceptance tests using a small evaluator for the workbook's Excel formula subset."""
from datetime import date, timedelta
import importlib.util
from pathlib import Path
import re
import subprocess
import sys

from openpyxl import load_workbook
from openpyxl.utils.datetime import to_excel
import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("build_money", HERE / "build_money.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture(scope="module")
def wb(tmp_path_factory):
    output = tmp_path_factory.mktemp("money") / "money.xlsx"
    builder.build_workbook(output)
    return load_workbook(output)


def evaluate(formula, cells, today):
    """Parse actual formula strings, with lazy IF and Excel date serials; no Excel needed."""
    tokens = re.findall(r'"[^"]*"|(?:Invoices!)?[A-Z]+\d+(?::[A-Z]+\d+)?|[A-Z]+|\d+|<>|>=|<=|[=<>+*/&(),-]', formula.lstrip("="))
    index = 0

    def parse(minimum=0):
        nonlocal index
        token = tokens[index]
        index += 1
        if index < len(tokens) and tokens[index] == "(":
            index += 1
            args = []
            if tokens[index] != ")":
                while True:
                    args.append(parse())
                    if tokens[index] != ",":
                        break
                    index += 1
            assert tokens[index] == ")"
            index += 1
            left = ("call", token, args)
        else:
            left = ("atom", token)
        precedence = {"=": 1, "<>": 1, "<": 1, ">": 1, ">=": 1, "<=": 1, "&": 2, "+": 3, "-": 3, "*": 4, "/": 4}
        while index < len(tokens) and precedence.get(tokens[index], -1) >= minimum:
            op = tokens[index]
            index += 1
            left = ("op", op, left, parse(precedence[op] + 1))
        return left

    def number(value):
        return to_excel(value) if isinstance(value, date) else ("" if value is None else value)

    def run(node):
        kind, name, *parts = node
        if kind == "atom":
            if name.startswith('"'):
                return name[1:-1]
            if name.isdigit():
                return int(name)
            if ":" in name:
                start, end = name.removeprefix("Invoices!").split(":")
                col = re.match(r'[A-Z]+', start)[0]
                return [number(cells.get(f'{col}{r}')) for r in range(int(re.search(r'\d+', start)[0]), int(re.search(r'\d+', end)[0]) + 1)]
            return number(cells.get(name.removeprefix("Invoices!")))
        if kind == "op":
            a, b = run(parts[0]), run(parts[1])
            if name == "&":
                return str(a) + str(b)
            if name in ("=", "<>", "<", ">", "<=", ">="):
                if a == "" and isinstance(b, (int, float)):
                    a = 0
                if b == "" and isinstance(a, (int, float)):
                    b = 0
                return {"=": lambda: a == b, "<>": lambda: a != b, "<": lambda: a < b, ">": lambda: a > b, "<=": lambda: a <= b, ">=": lambda: a >= b}[name]()
            a, b = (0 if x == "" else x for x in (a, b))
            return {"+": lambda: a+b, "-": lambda: a-b, "*": lambda: a*b, "/": lambda: a/b}[name]()
        args = parts[0]
        if name == "IF":
            return run(args[1] if run(args[0]) else args[2])
        values = [run(arg) for arg in args]
        if name == "TODAY":
            return to_excel(today)
        if name == "OR":
            return any(values)
        if name == "MAX":
            return max(values)
        if name in ("YEAR", "MONTH"):
            return today.year if name == "YEAR" else today.month
        if name == "DATE":
            year, month, day = values
            year += (month - 1) // 12
            month = (month - 1) % 12 + 1
            return to_excel(date(year, month, day))
        if name in ("SUMIFS", "COUNTIFS"):
            amounts, criteria = (values[0], values[1:]) if name == "SUMIFS" else ([1]*len(values[0]), values)

            def matches(value, criterion):
                op = re.match(r'^(<>|>=|<=|>|<|=)?(.*)$', str(criterion))
                operator, target = op[1] or "=", op[2]
                if target and re.fullmatch(r'-?\d+(\.\d+)?', target):
                    target = float(target)
                    if value == "":
                        value = 0
                if type(value) != type(target) and not isinstance(value, (int, float)):
                    return operator == "<>"
                return {"=": lambda: value == target, "<>": lambda: value != target, ">=": lambda: value >= target, "<=": lambda: value <= target, ">": lambda: value > target, "<": lambda: value < target}[operator]()

            return sum(0 if amount == "" else amount for row, amount in enumerate(amounts)
                       if all(matches(criteria[j][row], criteria[j+1]) for j in range(0, len(criteria), 2)))
        raise AssertionError(f"Unsupported function {name}")

    tree = parse()
    assert index == len(tokens)
    return run(tree)


def test_cli_and_workbook_structure(wb, tmp_path):
    # Run a copied builder so testing never overwrites the deliverable.
    script = tmp_path / "build_money.py"
    script.write_text((HERE / "build_money.py").read_text())
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    assert "Created" in result.stdout
    assert load_workbook(tmp_path / "freelancer_money_demo.xlsx").sheetnames == wb.sheetnames
    assert wb.sheetnames == ["START HERE", "Invoices", "Expenses", "Dashboard", "Scripts"]
    assert wb.calculation.fullCalcOnLoad and wb.calculation.forceFullCalc
    for name, last in [("Invoices", "M"), ("Expenses", "D")]:
        assert wb[name].freeze_panes == "A2"
        assert wb[name].auto_filter.ref == f"A1:{last}501"
    for row in range(2, 10):
        assert wb["Invoices"][f"A{row}"].value.startswith("SAMPLE -")
        assert wb["Invoices"][f"B{row}"].value.startswith("SAMPLE -")
    assert all(wb["Expenses"][f"C{r}"].value.startswith("SAMPLE -") for r in range(2, 5))


@pytest.mark.parametrize("due,paid,promised,count,last,status,days,chase", [
    (-20, -1, 5, 1, -10, "Paid", "", ""),
    (-1, None, None, 0, None, "Overdue", 1, 0),
    (0, None, None, 0, None, "Due soon", 0, 1),
    (7, None, None, 0, None, "Due soon", 0, 8),
    (8, None, None, 0, None, "Open", 0, 9),
    (None, None, None, 0, None, "Open", "", ""),
    (-40, None, 5, 2, -3, "Overdue", 40, 6),
    (-40, None, -2, 2, -12, "Overdue", 40, -1),
    (-40, None, 0, 2, -12, "Overdue", 40, 1),
    (-40, None, -2, 2, -1, "Overdue", 40, 6),
    (-75, None, None, 3, -8, "Overdue", 75, ""),
])
def test_invoice_logic(wb, due, paid, promised, count, last, status, days, chase):
    today = date(2026, 12, 11)
    cells = {"A2": "TEST-001", "K2": count}
    for col, offset in [("F", due), ("G", paid), ("L", promised), ("M", last)]:
        cells[f"{col}2"] = today + timedelta(days=offset) if offset is not None else None
    for col, expected in [("H", status), ("I", days), ("J", chase)]:
        if col == "J" and expected != "":
            expected = to_excel(today + timedelta(days=expected))
        assert evaluate(wb["Invoices"][f"{col}2"].value, cells, today) == expected


def test_all_prepared_formula_rows_and_blanks(wb):
    for row in range(2, 502):
        for col in "HIJ":
            formula = wb["Invoices"][f"{col}{row}"].value
            assert f"A{row}" in formula
            assert evaluate(formula, {}, date(2026, 12, 11)) == ""
    assert wb["Invoices"]["H501"].value.endswith('"Open")))))')


def test_dashboard_sample_totals_and_inputs(wb):
    today = date.today()
    cells = {cell.coordinate: cell.value for row in wb["Invoices"] for cell in row if cell.data_type != "f"}
    for row in range(2, 502):
        for col in "HIJ":
            cells[f"{col}{row}"] = evaluate(wb["Invoices"][f"{col}{row}"].value, cells, today)
    expected = {4: 6500, 5: 1200, 6: 5300, 7: 4, 8: 3600, 9: 1200, 18: 1700, 19: 800, 20: 2200, 21: 600, 22: 0}
    for row, value in expected.items():
        formula = wb["Dashboard"][f"B{row}"].value
        assert "501" in formula and "Invoices!" in formula
        assert evaluate(formula, cells, today) == value
    for inputs, tax, rate in [({}, 0, ""), ({"B11": .25, "B14": 40}, 300, 30), ({"B11": 0, "B14": 0}, 0, "")]:
        inputs["B5"] = 1200
        assert evaluate(wb["Dashboard"]["B12"].value, inputs, today) == tax
        assert evaluate(wb["Dashboard"]["B15"].value, inputs, today) == rate
    assert wb["Dashboard"]["B11"].value is None
    assert wb["Dashboard"]["B14"].value is None


def test_aging_boundaries_and_month_rollover(wb):
    today = date(2026, 12, 31)
    cells = {}
    # Day 60 belongs only to 31-60; 61 belongs only to 60+.
    for row, days in enumerate([0, 1, 30, 31, 60, 61, None], 2):
        cells.update({f"A{row}": str(row), f"D{row}": 100, f"F{row}": None if days is None else today-timedelta(days=days), f"I{row}": "" if days is None else days})
    for row, expected in [(18, 100), (19, 200), (20, 200), (21, 100), (22, 100)]:
        assert evaluate(wb["Dashboard"][f"B{row}"].value, cells, today) == expected
    assert evaluate(wb["Dashboard"]["B6"].value, cells, today) == 700
    for row, paid in enumerate([date(2026, 11, 30), date(2026, 12, 1), today, date(2027, 1, 1)], 2):
        cells[f"G{row}"] = paid
    assert evaluate(wb["Dashboard"]["B9"].value, cells, today) == 200


def test_validations_formatting_and_honesty(wb):
    for sheet, expected in [("Invoices", {"K2:K501", "D2:D501", "E2:E501", "F2:F501", "G2:G501", "L2:L501", "M2:M501"}), ("Expenses", {"A2:A501", "B2:B501", "D2:D501"}), ("Dashboard", {"B11", "B14"})]:
        validations = wb[sheet].data_validations.dataValidation
        assert {str(dv.sqref) for dv in validations} == expected
        assert all(dv.showErrorMessage and dv.errorStyle == "stop" for dv in validations)
    chase = next(dv for dv in wb["Invoices"].data_validations.dataValidation if dv.type == "whole")
    assert (chase.formula1, chase.formula2) == ("0", "3")
    assert {str(rule.sqref) for rule in wb["Invoices"].conditional_formatting} == {"H2:H501", "F2:F501", "J2:J501"}
    start = " ".join(str(c.value or "") for row in wb["START HERE"] for c in row)
    for phrase in ["not accounting software", "not accounting or tax advice", "File > Import", "A2:G9", "K2:M9", "A2:D4", "three-chase stop"]:
        assert phrase in start
    scripts = " ".join(str(c.value or "") for row in wb["Scripts"] for c in row)
    for phrase in ["gentle nudge", "firm reminder", "final notice", "[invoice #]", "stop reminders"]:
        assert phrase in scripts
    assert wb["START HERE"]["A1"].font.name == "Aptos Display"
    assert wb["Invoices"]["A1"].fill.fgColor.rgb.endswith("183153")
