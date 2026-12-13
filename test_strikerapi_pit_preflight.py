import unittest
from unittest.mock import patch

from strikerapi_pit_preflight import credits_remaining, run


class StrikerPITPreflightTests(unittest.TestCase):
    def test_credit_header_is_case_insensitive(self):
        self.assertEqual(credits_remaining({"x-CREDITS-remaining": "431"}), 431)

    def test_fresh_five_leagues_and_500_credit_balance_select_four_history_games(self):
        def fake(endpoint, params, key):
            self.assertEqual(endpoint, "get_data_status")
            return (
                {"data": {"datasets": [
                    {"dataset": "events", "status": "fresh", "last_updated": "2026-12-13T10:00:00Z"}
                ]}},
                200,
                {"X-Credits-Remaining": "495"},
            )
        report = run("test-key", call=fake)
        self.assertEqual(report["status"], "READY")
        self.assertEqual(report["leagues_checked"], 5)
        self.assertEqual(report["history_matches_per_club"], 4)
        self.assertEqual(report["event_credit_budget"], 400)
        self.assertEqual(report["schedule_credit_reserve"], 20)

    def test_stale_events_in_any_league_blocks_probe(self):
        calls = 0
        def fake(endpoint, params, key):
            nonlocal calls
            calls += 1
            status = "stale" if params["league"] == "seriea" else "fresh"
            return (
                {"data": {"datasets": [{"dataset": "events", "status": status}]}},
                200,
                {"X-Credits-Remaining": str(500-calls)},
            )
        report = run("test-key", call=fake)
        self.assertEqual(calls, 5)
        self.assertEqual(report["status"], "HOLD")
        self.assertFalse(report["events_fresh_all_leagues"])

    def test_low_balance_reduces_sample_without_exceeding_available_budget(self):
        def fake(endpoint, params, key):
            return (
                {"data": {"datasets": [{"dataset": "events", "status": "fresh"}]}},
                200,
                {"X-Credits-Remaining": "245"},
            )
        report = run("test-key", call=fake)
        self.assertEqual(report["history_matches_per_club"], 2)
        self.assertEqual(report["event_credit_budget"], 200)
        self.assertLessEqual(
            report["schedule_credit_reserve"] + report["event_credit_budget"], 245
        )

    def test_missing_credit_header_blocks_probe(self):
        def fake(endpoint, params, key):
            return (
                {"data": {"datasets": [{"dataset": "events", "status": "fresh"}]}},
                200,
                {},
            )
        report = run("test-key", call=fake)
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["leagues_checked"], 1)
        self.assertEqual(report["history_matches_per_club"], 0)
        self.assertIn("MISSING_X_CREDITS_REMAINING_HEADER", [x["error"] for x in report["errors"]])


if __name__ == "__main__":
    unittest.main()
