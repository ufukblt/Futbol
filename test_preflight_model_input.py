import tempfile, unittest
from pathlib import Path
from openpyxl import Workbook
from preflight_model_input import inspect_workbook, REQUIRED_COLUMNS, REQUIRED_SHEET

class WorkbookPreflightTests(unittest.TestCase):
    def make(self, rows):
        d=tempfile.TemporaryDirectory(); p=Path(d.name)/"book.xlsx"
        w=Workbook(); s=w.active; s.title=REQUIRED_SHEET; s.append(REQUIRED_COLUMNS)
        for r in rows:s.append(r)
        w.save(p); return d,p
    def test_missing_workbook_is_explicit(self):
        with tempfile.TemporaryDirectory() as d:
            r=inspect_workbook(Path(d)/"missing.xlsx",expected_sha=None,expected_rows=1)
        self.assertEqual(r["status"],"MISSING")
    def test_valid_synthetic_workbook_passes_when_expected_hash_is_disabled(self):
        d,p=self.make([["Premier League","2026-08-15","A","B",2,1,1.4,.8]])
        try:
            r=inspect_workbook(p,expected_sha=None,expected_rows=1)
            self.assertEqual(r["status"],"PASS"); self.assertEqual(r["data_rows"],1)
        finally:d.cleanup()
    def test_wrong_hash_fails_before_reading_workbook(self):
        d,p=self.make([["Premier League","2026-08-15","A","B",2,1,1.4,.8]])
        try:self.assertEqual(inspect_workbook(p,expected_sha="0"*64,expected_rows=1)["reason"],"CANONICAL_SHA256_MISMATCH")
        finally:d.cleanup()
    def test_duplicate_fixture_key_fails(self):
        row=["Premier League","2026-08-15","A","B",2,1,1.4,.8]
        d,p=self.make([row,row])
        try:self.assertIn("DUPLICATE_FIXTURE_KEYS",inspect_workbook(p,expected_sha=None,expected_rows=2)["reason"])
        finally:d.cleanup()
    def test_negative_xg_fails(self):
        d,p=self.make([["Premier League","2026-08-15","A","B",2,1,-.1,.8]])
        try:self.assertIn("NEGATIVE_XG",inspect_workbook(p,expected_sha=None,expected_rows=1)["reason"])
        finally:d.cleanup()
    def test_missing_column_fails(self):
        d=tempfile.TemporaryDirectory(); p=Path(d.name)/"bad.xlsx"
        w=Workbook(); s=w.active; s.title=REQUIRED_SHEET; s.append(REQUIRED_COLUMNS[:-1]); w.save(p)
        try:self.assertEqual(inspect_workbook(p,expected_sha=None,expected_rows=0)["missing_columns"],["Dep xG"])
        finally:d.cleanup()
if __name__=="__main__":unittest.main()
