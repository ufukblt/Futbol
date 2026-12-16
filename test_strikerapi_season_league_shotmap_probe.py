import tempfile
import unittest
from pathlib import Path

from strikerapi_season_league_shotmap_probe import (
    collect, final_game_rows, shotmap_summary, COSTS,
)


class StrikerApiPerGamePitShotmapTests(unittest.TestCase):
    def make_caller(self, start_balance=500, coverage="full", missing_header=False):
        balance = {"value": start_balance}
        calls = []

        def caller(endpoint, params, key):
            calls.append((endpoint, params))
            balance["value"] -= COSTS[endpoint]
            if endpoint == "get_data_status":
                payload = {"data": {"datasets": []}}
            elif endpoint == "list_games":
                slug = params["league"]
                payload = {"data": {"games": [
                    {
                        "game_id": f"{slug}-{i}", "season": params["season"],
                        "stage": "Regular Season", "date": f"2026-12-{10-i:02d}",
                        "starts_at": f"2026-12-{10-i:02d}T18:00:00Z",
                        "status": "final", "shot_coverage": coverage,
                        "home": {"team_id": f"{slug}-h{i}", "name": "Home", "score": 2},
                        "away": {"team_id": f"{slug}-a{i}", "name": "Away", "score": 1},
                    } for i in range(4)
                ], "count": 4}}
            else:
                game_id = params["game_id"]
                payload = {"data": {
                    "shot_coverage": "full", "model_version": "pit-scale-v2",
                    "shots_total": 2, "totals": {"xg_point_in_time": 0.3},
                    "shots": [
                        {"game_id": game_id, "team_id": "home", "xg_point_in_time": 0.2},
                        {"game_id": game_id, "team_id": "away", "xg_point_in_time": 0.1},
                    ],
                }}
            headers = {} if missing_header else {"X-Credits-Remaining": str(balance["value"])}
            return payload, 200, headers

        return caller, calls, balance

    def test_collects_three_full_coverage_games_per_league_by_game_id(self):
        caller, calls, balance = self.make_caller()
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), max_credits=200, reserve_credits=300,
                              season=2026, max_games_per_league=3, caller=caller)
            self.assertEqual(summary["snapshot_count"], 21)
            self.assertEqual(summary["estimated_credits_used"], 161)
            self.assertEqual(summary["provider_credits_remaining"], 339)
            self.assertEqual(len(summary["league_stats"]), 5)
            self.assertTrue(all(x["selected_games"] == 3 and x["model_eligible_games"] == 3
                                for x in summary["league_stats"].values()))
            shot_calls = [x for x in calls if x[0] == "get_shot_map"]
            self.assertEqual(len(shot_calls), 15)
            self.assertTrue(all(set(x[1]) == {"game_id", "league", "include_shots"}
                                for x in shot_calls))
            self.assertTrue(all(x[1]["include_shots"] is True for x in shot_calls))
            self.assertGreaterEqual(balance["value"], 300)

    def test_already_ingested_game_ids_are_skipped_before_paid_shotmap_calls(self):
        caller, calls, _ = self.make_caller()
        excluded = {f"{slug}-{i}" for slug in ("bundesliga","soccer","laliga","seriea","ligue1")
                    for i in range(3)}
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), max_credits=200, reserve_credits=300,
                              season=2026, max_games_per_league=3,
                              caller=caller, exclude_game_ids=excluded)
            self.assertEqual(len([x for x in calls if x[0] == "get_shot_map"]), 0)
            self.assertTrue(all(x["selected_games"] == 0
                                for x in summary["league_stats"].values()))

    def test_partial_or_unknown_list_coverage_is_not_requested(self):
        caller, calls, _ = self.make_caller(coverage="partial")
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), caller=caller)
            self.assertEqual(len([x for x in calls if x[0] == "get_shot_map"]), 0)
            self.assertTrue(all(x["selected_games"] == 0
                                for x in summary["league_stats"].values()))

    def test_current_low_credit_balance_protects_300_credit_pit_reserve(self):
        caller, calls, balance = self.make_caller(start_balance=48)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), max_credits=200, reserve_credits=300,
                              caller=caller)
            self.assertEqual(summary["stop_reason"], "PIT_CREDIT_RESERVE_PROTECTED")
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["snapshot_count"], 1)
            self.assertEqual(balance["value"], 47)

    def test_missing_credit_header_stops_before_list_games(self):
        caller, calls, _ = self.make_caller(missing_header=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("key", Path(tmp), caller=caller)
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["snapshot_count"], 1)
            self.assertEqual(summary["stop_reason"], "CREDIT_HEADER_MISSING_STOPPED")

    def test_final_game_selector_requires_completed_score_and_full_coverage(self):
        payload = {"data": {"games": [
            {"game_id": "full", "status": "final", "shot_coverage": "full",
             "starts_at": "2026-12-01T18:00:00Z",
             "home": {"name": "H", "score": 1}, "away": {"name": "A", "score": 0}},
            {"game_id": "partial", "status": "final", "shot_coverage": "partial",
             "starts_at": "2026-12-02T18:00:00Z",
             "home": {"name": "H", "score": 1}, "away": {"name": "A", "score": 0}},
            {"game_id": "scheduled", "status": "scheduled", "shot_coverage": "full",
             "starts_at": "2026-12-03T18:00:00Z",
             "home": {"name": "H", "score": None}, "away": {"name": "A", "score": None}},
        ]}}
        self.assertEqual([x["game_id"] for x in final_game_rows(payload)], ["full"])

    def test_shotmap_requires_full_coverage_both_teams_and_pit_xg(self):
        payload = {"data": {"shot_coverage": "full", "shots": [
            {"game_id": "g1", "team_id": "h", "xg_point_in_time": 0.2},
            {"game_id": "g1", "team_id": "a", "xg_point_in_time": 0.1},
        ]}}
        self.assertTrue(shotmap_summary(payload, "g1")["model_eligible"])
        self.assertFalse(shotmap_summary(payload, "g2")["model_eligible"])
        partial = {"data": {"shot_coverage": "partial", "shots": payload["data"]["shots"]}}
        self.assertFalse(shotmap_summary(partial, "g1")["model_eligible"])


if __name__ == "__main__":
    unittest.main()
