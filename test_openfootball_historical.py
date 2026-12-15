import unittest
from openfootball_historical import parse_source_text

class OpenFootballHistoricalTests(unittest.TestCase):
    def test_parses_results_and_year_rollover(self):
        source = """= Test League
Fri Dec 19 2025
  20:30  Club A  2-1 (1-0)  Club B
Sat Jan 3
  15:30  Club C  0-0 (0-0)  Club D
"""
        rows=parse_source_text(source,"Test League")
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["date"],"2025-12-19")
        self.assertEqual(rows[1]["date"],"2026-01-03")
        self.assertEqual((rows[0]["home_goals"],rows[0]["away_goals"]),(2,1))

    def test_ignores_unplayed_fixtures(self):
        source = """= Test League
Fri Aug 22 2025
  20:30  Club A  v  Club B
  20:30  Club C  1-0  Club D
"""
        rows=parse_source_text(source,"Test League")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["home"],"Club C")

    def test_duplicate_match_keys_fail(self):
        source = """= Test League
Fri Aug 22 2025
  20:30  Club A  1-0  Club B
  20:30  Club A  2-0  Club B
"""
        with self.assertRaises(ValueError):
            parse_source_text(source,"Test League")

    def test_match_without_date_fails(self):
        with self.assertRaises(ValueError):
            parse_source_text("  20:30  Club A  1-0  Club B","Test League")

if __name__=="__main__":
    unittest.main()
