import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from strikerapi_results_fixtures_collector import collect, COSTS


class StrikerApiResultsFixturesTests(unittest.TestCase):
    def make_caller(self, start_balance=500, missing_header=False):
        balance = {"value": start_balance}
        calls = []

        def caller(endpoint, params, key):
            calls.append((endpoint, params))
            balance["value"] -= COSTS[endpoint]
            if endpoint == "get_data_status":
                payload = {"data": {"datasets": []}}
            else:
                slug = params["league"]
                if params["status"] == "final":
                    games = [
                        {"game_id": f"{slug}-final-1", "status": "final",
                         "starts_at": "2026-12-01T18:00:00Z",
                         "home": {"name": "Home", "team_id": "h1", "score": 2},
                         "away": {"name": "Away", "team_id": "a1", "score": 1}},
                        {"game_id": f"{slug}-final-2", "status": "final",
                         "starts_at": "2026-12-08T18:00:00Z",
                         "home": {"name": "Home2", "team_id": "h2", "score": 0},
                         "away": {"name": "Away2", "team_id": "a2", "score": 0}},
                        {"game_id": f"{slug}-bad-score", "status": "final",
                         "starts_at": "2026-12-09T18:00:00Z",
                         "home": {"name": "Home3", "team_id": "h3", "score": None},
                         "away": {"name": "Away3", "team_id": "a3", "score": 1}},
                    ]
                else:
                    games = [
                        {"game_id": f"{slug}-scheduled-1", "status": "scheduled",
                         "starts_at": "2026-12-20T18:00:00Z",
                         "home": {"name": "Home", "team_id": "h1", "score": None},
                         "away": {"name": "Away", "team_id": "a1", "score": None}},
                        {"game_id": f"{slug}-scheduled-outside", "status": "scheduled",
                         "starts_at": "2027-03-01T18:00:00Z",
                         "home": {"name": "Home2", "team_id": "h2", "score": None},
                         "away": {"name": "Away2", "team_id": "a2", "score": None}},
                    ]
                payload = {"data": {"games": games}}
            headers = {} if missing_header else {"X-Credits-Remaining": str(balance["value"])}
            return payload, 200, headers

        return caller, calls, balance

    def test_collects_five_league_results_and_upcoming_fixtures(self):
        caller, calls, balance = self.make_caller()
        fixed_now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), max_credits=200, reserve_credits=300,
                              season=2026, limit=200, future_days=60,
                              caller=caller, now=fixed_now)
            self.assertEqual(summary["snapshot_count"], 11)
            self.assertEqual(summary["estimated_credits_used"], 21)
            self.assertEqual(summary["provider_credits_remaining"], 479)
            self.assertEqual(summary["results_count"], 10)
            self.assertEqual(summary["fixtures_count"], 5)
            self.assertEqual(len([x for x in calls if x[0] == "list_games"]), 10)
            self.assertTrue(all(x[1]["stage"] == "league" for x in calls if x[0] == "list_games"))
            self.assertTrue(all(x[1]["limit"] == 200 for x in calls if x[0] == "list_games"))
            self.assertTrue(all(x["uses_open_matchday"] is False and x["uses_espn"] is False
                                for _ in [0] for x in [summary]))
            self.assertGreaterEqual(balance["value"], 300)
            results = list(csv.DictReader((Path(tmp) / "results.csv").open(encoding="utf-8")))
            fixtures = list(csv.DictReader((Path(tmp) / "fixtures.csv").open(encoding="utf-8")))
            self.assertEqual(len(results), 10)
            self.assertEqual(len(fixtures), 5)
            import re
            self.assertTrue(all(re.match(r"^strikerapi_list_games:[a-z0-9_]+:\\d{13}:[0-9a-f]{64}$", r["source_snapshot_id"]) for r in results + fixtures))

    def test_current_credit_balance_below_reserve_stops_before_list_games(self):
        caller, calls, balance = self.make_caller(start_balance=48)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), reserve_credits=300,
                              caller=caller, now=datetime(2026, 12, 17, tzinfo=timezone.utc))
            self.assertEqual(summary["stop_reason"], "PIT_CREDIT_RESERVE_PROTECTED")
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["snapshot_count"], 1)
            self.assertEqual(balance["value"], 47)

    def test_missing_credit_header_stops_fail_closed(self):
        caller, calls, _ = self.make_caller(missing_header=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), caller=caller,
                              now=datetime(2026, 12, 17, tzinfo=timezone.utc))
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["snapshot_count"], 1)
            self.assertEqual(summary["stop_reason"], "CREDIT_HEADER_MISSING_STOPPED")

    def test_rejects_naive_now(self):
        caller, _, _ = self.make_caller()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "timezone-aware"):
                collect("key", Path(tmp), caller=caller, now=datetime(2026, 12, 17))


if __name__ == "__main__":
    unittest.main()
