import unittest
from unittest.mock import patch
import footballcharts_acceptance_probe as probe


class FootballChartsAcceptanceTests(unittest.TestCase):
    def test_five_league_probe_and_five_match_xg_history(self):
        catalog = {"leagues": [{"league": code, "seasons": ["2026-2027"]}
                               for code in probe.LEAGUES.values()]}
        results = {"matches": []}
        for i in range(5):
            results["matches"].append({
                "id": i + 1, "kickoff_utc": f"2026-12-{i+1:02d}T15:00:00Z",
                "homeTeam": "Arsenal", "awayTeam": f"Opponent {i}",
                "score": "1:0", "stats": {
                    "home": {"xg": 1.2, "shots": 10, "corners": 4, "yellow_cards": 1},
                    "away": {"xg": 0.4, "shots": 5, "corners": 2, "yellow_cards": 2},
                }
            })
        fixtures = {"matches": [{"status": "scheduled", "home_team": "Arsenal"}]}

        def fake_request(path, key, timeout=25):
            meta = {"http_status": 200, "captured_at_utc": "2026-12-13T10:00:00Z",
                    "sha256": "a" * 64, "source_url": "https://football-charts.com/example",
                    "attribution": probe.ATTRIBUTION}
            if path == "/leagues/":
                return meta, catalog
            if path.endswith("/results/?season=2026-2027"):
                return meta, results
            if path.endswith("/fixtures/"):
                return meta, fixtures
            raise AssertionError(path)

        with patch.object(probe, "request_json", side_effect=fake_request), patch.object(probe.time, "sleep"):
            report = probe.run_probe("test-key", "2026-2027", 0)
        self.assertEqual(report["request_count"], 11)
        self.assertEqual(set(report["by_league"]), set(probe.LEAGUES))
        row = report["by_league"]["Premier League"]
        self.assertTrue(row["season_available"])
        self.assertEqual(row["results"]["matches_with_complete_team_xg"], 5)
        self.assertEqual(row["results"]["teams_with_five_complete_xg_matches"], 1)
        self.assertTrue(row["attribution_verified"])
        self.assertFalse(report["raw_payloads_persisted"])

    def test_missing_xg_is_not_zero(self):
        matches = [{"kickoff_utc": "2026-12-12T10:00:00Z", "homeTeam": "A", "awayTeam": "B",
                    "stats": {"home": {"shots": 5}, "away": {"xg": 0.3}}}]
        result = probe.summarize_results(matches)
        self.assertEqual(result["matches_with_complete_team_xg"], 0)
        self.assertEqual(result["teams_with_five_complete_xg_matches"], 0)

    def test_naive_kickoff_does_not_enter_team_history(self):
        matches = [{"kickoff_utc": "2026-12-12T10:00:00", "homeTeam": "A", "awayTeam": "B",
                    "stats": {"home": {"xg": 0.8}, "away": {"xg": 0.5}}}]
        result = probe.summarize_results(matches)
        self.assertEqual(result["matches_with_complete_team_xg"], 1)
        self.assertEqual(result["teams_with_five_complete_xg_matches"], 0)
        self.assertEqual(result["teams_seen_with_complete_xg"], 0)

    @patch("footballcharts_acceptance_probe.urlopen")
    def test_no_key_mode_sends_no_authorization_header(self, mock_urlopen):
        class FakeResponse:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"leagues":[]}'
        mock_urlopen.return_value = FakeResponse()
        result, payload = probe.request_json("/leagues/", "")
        request = mock_urlopen.call_args.args[0]
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(payload, {"leagues": []})


if __name__ == "__main__":
    unittest.main()
