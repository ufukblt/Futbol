import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook
from preflight_model_input import inspect_workbook, REQUIRED_COLUMNS, REQUIRED_SHEET

class WorkbookPreflightTests(unittest.TestCase):
    def test_missing_workbook_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            result = inspect_workbook(Path(directory) / "missing.xlsx")
        self.assertEqual(result["status"], "MISSING")
        self.assertEqual(result["reason"], "CANONICAL_WORKBOOK_NOT_PRESENT")

    def test_required_sheet_and_columns_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "canonical.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = REQUIRED_SHEET
            sheet.append(REQUIRED_COLUMNS)
            sheet.append(["Premier League", "2026-08-15", "Team A", "Team B", 2, 1, 1.4, 0.8])
            workbook.save(path)
            result = inspect_workbook(path)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["data_rows"], 1)
        self.assertEqual(len(result["sha256"]), 64)

    def test_missing_column_fails_without_guessing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "incomplete.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = REQUIRED_SHEET
            sheet.append(REQUIRED_COLUMNS[:-1])
            sheet.append(["Premier League", "2026-08-15", "Team A", "Team B", 2, 1, 1.4])
            workbook.save(path)
            result = inspect_workbook(path)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["missing_columns"], ["Dep xG"])

if __name__ == "__main__":
    unittest.main()
