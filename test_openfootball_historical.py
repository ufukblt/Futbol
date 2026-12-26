import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from io import BytesIO
from openfootball_historical import parse_source_text, fetch_bytes

class OpenFootballHistoricalTests(unittest.TestCase):
    def test_fetch_retries_transient_503_then_succeeds(self):
        response=BytesIO(b"verified")
        response.status=200
        with patch("openfootball_historical.urllib.request.urlopen",
                   side_effect=[HTTPError("https://example.test",503,"busy",{},None),response]), \
             patch("openfootball_historical.time.sleep") as sleeper:
            self.assertEqual(fetch_bytes("https://example.test"),b"verified")
            sleeper.assert_called_once_with(1)

    def test_fetch_does_not_retry_permanent_404(self):
        with patch("openfootball_historical.urllib.request.urlopen",
                   side_effect=HTTPError("https://example.test",404,"missing",{},None)), \
             patch("openfootball_historical.time.sleep") as sleeper:
            with self.assertRaises(HTTPError):
                fetch_bytes("https://example.test")
            sleeper.assert_not_called()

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

    def test_parses_legacy_v_delimited_matches_with_optional_time(self):
        source = """= Deutsche Bundesliga 2014/15
Fri Aug 22 2014
  20:30  Bayern München  v VfL Wolfsburg  2-1 (1-0)
Sat Aug 23
  15:30  1899 Hoffenheim  v FC Augsburg  2-0 (2-0)
          Hannover 96  v FC Schalke 04  2-1 (0-0)
"""
        rows=parse_source_text(source,"Bundesliga",season_start=2014,season_label="2014-15")
        self.assertEqual(len(rows),3)
        self.assertEqual([r["date"] for r in rows],["2014-08-22","2014-08-23","2014-08-23"])
        self.assertEqual(rows[2]["home"],"Hannover 96")
        self.assertEqual(rows[2]["away"],"FC Schalke 04")
        self.assertEqual(rows[0]["season"],"2014-15")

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
