import unittest
from datetime import datetime, timezone

from collect_espn_scoreboard import DAYS_AHEAD, DAYS_BACK, scoreboard_dates, normalize_event

class ESPNScoreboardWindowTests(unittest.TestCase):
    def test_scoreboard_window_includes_past_audit_recovery_and_future_fixtures(self):
        now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        dates = scoreboard_dates(now)
        self.assertEqual(len(dates), DAYS_BACK + DAYS_AHEAD + 1)
        self.assertEqual(dates[0], "20261209")
        self.assertEqual(dates[DAYS_BACK], "20261216")
        self.assertEqual(dates[-1], "20270214")
        self.assertEqual(len(dates), len(set(dates)))

    def test_normalizer_preserves_completed_status_and_scores(self):
        event = {
            "id": "123",
            "name": "Home v Away",
            "date": "2026-12-14T20:00:00Z",
            "status": {"type": {"name": "STATUS_FINAL", "state": "post", "completed": True}},
            "competitions": [{"competitors": [
                {"homeAway": "home", "score": "2", "team": {"id": "h", "displayName": "Home"}},
                {"homeAway": "away", "score": "1", "team": {"id": "a", "displayName": "Away"}},
            ]}],
        }
        normalized = normalize_event(event, "Premier League", "eng.1")
        self.assertTrue(normalized["completed"])
        self.assertEqual(normalized["status_state"], "post")
        self.assertEqual([x["score"] for x in normalized["teams"]], ["2", "1"])

if __name__ == "__main__":
    unittest.main()
