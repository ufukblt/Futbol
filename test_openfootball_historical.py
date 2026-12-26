import unittest
import base64
import json
from unittest.mock import patch
from urllib.error import HTTPError
from io import BytesIO
from openfootball_historical import parse_source_text, fetch_bytes, SOURCES

class OpenFootballHistoricalTests(unittest.TestCase):
    def test_2025_26_prior_snapshots_precede_2026_27_first_target_kickoff(self):
        first_target = "2026-08-15T00:00:00Z"
        self.assertEqual(set(SOURCES), {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"})
        for league, (_, commit, path, commit_at) in SOURCES.items():
            self.assertTrue(commit)
            self.assertIn("2025-26", path)
            self.assertLess(commit_at, first_target, league)

    def test_fetch_retries_transient_503_then_succeeds(self):
        response=BytesIO(b"verified")
        response.status=200
        with patch("openfootball_historical.urllib.request.urlopen",
                   side_effect=[HTTPError("https://example.test",503,"busy",{},None),response]), \
             patch("openfootball_historical.time.sleep") as sleeper:
            self.assertEqual(fetch_bytes("https://example.test"),b"verified")
            sleeper.assert_called_once_with(1)

    def test_fetch_uses_pinned_github_api_after_raw_cdn_503(self):
        api_payload = {
            "encoding": "base64",
            "content": base64.b64encode(b"pinned-source-bytes").decode("ascii"),
        }
        api_response = BytesIO(json.dumps(api_payload).encode("utf-8"))
        api_response.status = 200
        raw_url = "https://raw.githubusercontent.com/openfootball/england/abcdef1234567890/2025-26/1-premierleague.txt"
        with patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}), \
             patch("openfootball_historical.urllib.request.urlopen",
                   side_effect=[HTTPError(raw_url,503,"busy",{},None),api_response]) as mocked, \
             patch("openfootball_historical.time.sleep"):
            self.assertEqual(fetch_bytes(raw_url, retries=0), b"pinned-source-bytes")
        self.assertEqual(mocked.call_count, 2)
        self.assertIn("api.github.com/repos/openfootball/england/contents/2025-26/1-premierleague.txt", mocked.call_args_list[1].args[0].full_url)
        self.assertIn("ref=abcdef1234567890", mocked.call_args_list[1].args[0].full_url)
        self.assertEqual(mocked.call_args_list[1].args[0].get_header("Authorization"), "Bearer test-token")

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
        self.assertEqual(rows[0]["result_status"],"FINAL")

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

    def test_awarded_result_keeps_both_team_names_and_status(self):
        source = """= Deutsche Bundesliga 2024/25
Sat Apr 12 2025
  15:30  1. FC Union Berlin      v VfL Bochum 1848          0-2 [awarded]
"""
        rows = parse_source_text(source, "Bundesliga", season_start=2024, season_label="2024-25")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["home"], "1. FC Union Berlin")
        self.assertEqual(rows[0]["away"], "VfL Bochum 1848")
        self.assertEqual((rows[0]["home_goals"], rows[0]["away_goals"]), (0, 2))
        self.assertEqual(rows[0]["result_status"], "AWARDED")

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
