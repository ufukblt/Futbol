import unittest
from probe_strikerapi_pit import inspect_league, run, ProviderError


class StrikerPITProbeTests(unittest.TestCase):
    def test_all_shots_must_have_point_in_time_xg(self):
        def fake(endpoint, params, api_key):
            if endpoint == "get_data_status":
                return {"datasets": [{"dataset": "events", "status": "fresh"}]}
            if endpoint == "list_games":
                return {"games": [{"game_id": "g1", "date": "2026-12-12"}]}
            if endpoint == "get_events":
                return {"events": [
                    {"shot": {"xg_point_in_time": 0.21}},
                    {"shot": {"xg_point_in_time": 0.04}},
                ]}
            raise AssertionError(endpoint)

        result = inspect_league("Premier League", "soccer", "test-key", call=fake)
        self.assertEqual(result["status"], "PIT_COMPLETE")
        self.assertEqual(result["shots"], 2)
        self.assertEqual(result["pit_values"], 2)

    def test_null_pit_values_are_not_replaced_with_current_xg(self):
        def fake(endpoint, params, api_key):
            if endpoint == "get_data_status":
                return {"datasets": [{"dataset": "events", "status": "fresh"}]}
            if endpoint == "list_games":
                return {"games": [{"game_id": "g1", "date": "2026-12-12"}]}
            if endpoint == "get_events":
                return {"events": [
                    {"shot": {"xg_point_in_time": 0.21, "xg": 0.31}},
                    {"shot": {"xg_point_in_time": None, "xg": 0.18}},
                ]}
            raise AssertionError(endpoint)

        result = inspect_league("Premier League", "soccer", "test-key", call=fake)
        self.assertEqual(result["status"], "PIT_PARTIAL_OR_NULL")
        self.assertFalse(result["pit_complete"])
        self.assertEqual(result["pit_values"], 1)

    def test_empty_league_match_list_is_missing_not_zero_xg(self):
        def fake(endpoint, params, api_key):
            if endpoint == "get_data_status":
                return {"datasets": [{"dataset": "events", "status": "fresh"}]}
            if endpoint == "list_games":
                return {"games": []}
            raise AssertionError(endpoint)

        result = inspect_league("Ligue 1", "ligue1", "test-key", call=fake)
        self.assertEqual(result["status"], "NO_FINISHED_LEAGUE_MATCH")
        self.assertIsNone(result["pit_complete"])

    def test_credit_budget_is_bounded_for_five_leagues(self):
        from unittest.mock import patch

        fake_rows = {
            "Premier League": {"league": "Premier League", "status": "PIT_COMPLETE",
                               "matches_probed": 1, "shots": 1, "pit_values": 1,
                               "pit_complete": True},
            "La Liga": {"league": "La Liga", "status": "PIT_COMPLETE",
                        "matches_probed": 1, "shots": 1, "pit_values": 1,
                        "pit_complete": True},
            "Serie A": {"league": "Serie A", "status": "PIT_COMPLETE",
                        "matches_probed": 1, "shots": 1, "pit_values": 1,
                        "pit_complete": True},
            "Bundesliga": {"league": "Bundesliga", "status": "PIT_COMPLETE",
                           "matches_probed": 1, "shots": 1, "pit_values": 1,
                           "pit_complete": True},
            "Ligue 1": {"league": "Ligue 1", "status": "PIT_COMPLETE",
                        "matches_probed": 1, "shots": 1, "pit_values": 1,
                        "pit_complete": True},
        }
        with patch("probe_strikerapi_pit.inspect_league",
                   side_effect=lambda label, league, api_key, season: fake_rows[label]):
            report = run("test-key")
        self.assertEqual(report["credit_budget_estimate"]["estimated_credits"], 65)
        self.assertEqual(report["leagues_pit_complete"], 5)
        self.assertFalse(report["production_approval"])

    def test_missing_key_is_blocked(self):
        with self.assertRaises(ProviderError):
            run("")


if __name__ == "__main__":
    unittest.main()
