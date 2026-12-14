import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import bsd_collector as bc


class BSDCollectorTests(unittest.TestCase):
    def test_exact_league_matching_fails_closed(self):
        match, state = bc.choose_league(
            {"results": [{"id": 39, "name": "Premier League"}]},
            "Premier League", {"premier league"}
        )
        self.assertEqual(state, "MATCHED")
        self.assertEqual(match["id"], 39)
        match, state = bc.choose_league(
            {"results": [{"id": 39, "name": "Premier League"},
                         {"id": 40, "name": "Premier League 2"}]},
            "Premier League", {"premier league"}
        )
        self.assertEqual(state, "MATCHED")
        self.assertEqual(match["id"], 39)
        match, state = bc.choose_league(
            {"results": [{"id": 39, "name": "Premier League"},
                         {"id": 41, "name": "Premier League"}]},
            "Premier League", {"premier league"}
        )
        self.assertEqual(state, "AMBIGUOUS")
        self.assertIsNone(match)

    def test_all_five_leagues_capture_independent_payload_hashes(self):
        responses = []
        for country, (name, aliases) in bc.TARGETS.items():
            responses.extend([
                {"results": [{"id": len(responses) + 1, "name": name}]},
                {"data": {"id": 2026, "name": "2026/27", "is_current": True}},
                {"results": [{"id": f"event-{country}", "status": "upcoming"}]},
                {"data": {"id": f"event-{country}", "unavailable_players": []}},
                {"data": {"stats": {"home": {"xg": 1.1}, "away": {"xg": 0.8}},
                          "shotmap": [{"xg": 0.2}]}},
                {"data": {"lineup_status": "confirmed",
                          "home": {"confirmed": True}, "away": {"confirmed": True}}},
                {"data": {"odds": [{"market": "1x2", "consensus": True}]}},
            ])
        with tempfile.TemporaryDirectory() as tmp:
            with patch("bsd_collector.request_json",
                       side_effect=[(x, 200, {"X-RateLimit-Remaining": "7000"}) for x in responses]):
                result = bc.collect(date(2026, 12, 14), date(2026, 12, 21),
                                    Path(tmp), "test-key", max_events=10, delay=0)
            self.assertTrue(result["acceptance"]["all_five_leagues_resolved"])
            self.assertEqual(result["events_seen"], 5)
            self.assertEqual(result["lineups_confirmed_both_sides"], 5)
            self.assertEqual(result["shotmaps_nonempty"], 5)
            self.assertEqual(result["odds_consensus_available"], 5)
            self.assertEqual(len(result["records"]), 35)
            for record in result["records"]:
                self.assertEqual(len(record["sha256"]), 64)
                self.assertTrue(Path(record["path"]).exists())
            summary = json.loads((Path(tmp) / "sanitized_summary.json").read_text())
            self.assertNotIn('"shotmap":', json.dumps(summary).casefold())
            self.assertNotIn('"unavailable_players":', json.dumps(summary).casefold())
            self.assertEqual(summary["raw_payload_count"], 35)

    def test_predicted_lineups_never_count_as_confirmed(self):
        lineup = {"data": {"lineup_status": "predicted",
                           "home": {"confirmed": False}, "away": {"confirmed": False}}}
        obj = bc.object_data(lineup)
        self.assertEqual(obj["lineup_status"], "predicted")
        self.assertFalse(obj["home"]["confirmed"])

    def test_null_injury_field_is_not_converted_to_empty_list(self):
        detail = {"data": {"unavailable_players": None}}
        self.assertIsNone(bc.object_data(detail)["unavailable_players"])

    def test_missing_league_is_not_auto_matched_by_partial_name(self):
        match, state = bc.choose_league(
            {"results": [{"id": 10, "name": "Premier League 2"}]},
            "Premier League", {"premier league"}
        )
        self.assertIsNone(match)
        self.assertEqual(state, "NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
