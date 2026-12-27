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
                {"results": [{"id": f"league-{country}", "name": name}]},
                {"data": {"id": 2026, "name": "2026/27", "is_current": True}},
                {"results": [{"id": f"event-{country}", "status": "upcoming"}]},
                {"data": {"id": f"event-{country}", "unavailable_players": []}},
                {"data": {"stats": {"home": {"xg": 1.1}, "away": {"xg": 0.8}},
                          "shotmap": [{"xg": 0.2}]}},
                {"data": {"lineup_status": "confirmed",
                          "lineups": {"home": [{"player_id": 1}], "away": [{"player_id": 2}]}}},
                {"data": {"odds": [{"market": "1x2", "consensus": True}]}},
            ])
        with tempfile.TemporaryDirectory() as tmp:
            with patch("bsd_collector.request_json",
                       side_effect=[(x, 200, {"X-RateLimit-Remaining": "7000"}) for x in responses]):
                result = bc.collect(date(2026, 12, 14), date(2026, 12, 21),
                                    Path(tmp), "test-key", max_events=10, delay=0)
            self.assertTrue(result["acceptance"]["all_five_leagues_resolved"])
            self.assertEqual(result["events_seen"], 5)
            self.assertEqual(result["lineups_confirmed_status_available"], 5)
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

    def test_season_id_prefers_explicit_season_id_over_parent_id(self):
        self.assertEqual(bc.get_season_id({"id": 1, "season_id": 2026}), "2026")
        self.assertEqual(bc.get_season_id({"id": 15}), "15")
        self.assertEqual(bc.get_season_id({"current_season": {"id": 2026}}), "2026")
        self.assertEqual(bc.get_season_id({"data": {"seasons": [{"id": 2026, "is_current": True}]}}), "2026")
        self.assertEqual(bc.get_season_id({"current_season": 2026}), "2026")
        self.assertIsNone(bc.get_season_id({"seasons": [{"id": 2025}, {"id": 2026}]}))
        self.assertIsNone(bc.get_season_id({}))

    def test_finished_probe_is_bounded_per_league_and_counts_shot_xg_fields(self):
        responses = []
        for index, (country, (name, aliases)) in enumerate(bc.TARGETS.items()):
            responses.extend([
                {"results": [{"id": f"league-{country}", "name": name}]},
                {"data": {"id": 2026, "name": "2026/27", "is_current": True}},
                {"results": [
                    {"id": f"finished-{country}-1", "status": "finished"},
                    {"id": f"finished-{country}-2", "status": "finished"},
                ]},
                {"data": {"id": f"finished-{country}-1", "unavailable_players": None}},
                {"data": {"stats": {"home": {"xg": {"actual": 1.1, "estimated": False}},
                                          "away": {"xg": {"actual": 0.8, "estimated": False}}},
                          "shotmap": [{"expected_goals": 0.2, "xg_estimated": False, "home": True},
                                      {"xg": 0.4, "xg_estimated": False, "home": False}]}},
                {"data": {"lineup_status": "confirmed",
                          "lineups": {"home": [{"player_id": 1}], "away": [{"player_id": 2}]}}},
                {"data": {"odds": [{"market": "1x2", "consensus": True}]}},
            ])
        with tempfile.TemporaryDirectory() as tmp:
            with patch("bsd_collector.request_json",
                       side_effect=[(x, 200, {}) for x in responses]) as mocked:
                result = bc.collect(
                    date(2026, 10, 1), date(2026, 12, 25), Path(tmp), "test-key",
                    max_events=15, delay=0, status="finished", max_events_per_league=1
                )
        self.assertEqual(result["fixture_status_filter"], "finished")
        self.assertEqual(result["events_seen"], 5)
        self.assertEqual(result["shotmap_shots_returned"], 10)
        self.assertEqual(result["shotmap_shots_with_nonnull_xg"], 10)
        self.assertEqual(result["shotmap_xg_field_counts"], {"expected_goals": 5, "xg": 5})
        self.assertEqual(result["matches_with_match_level_xg"], 5)
        self.assertEqual(result["matches_with_shotmap_xg"], 5)
        self.assertEqual(result["xg_reconciliation_matches"], 5)
        self.assertEqual(result["xg_reconciliation_within_0_05"], 0)
        self.assertEqual(result["matches_with_measured_match_xg"], 5)
        self.assertEqual(result["measured_shot_xg_count"], 10)
        self.assertEqual(result["estimated_shot_xg_count"], 0)
        self.assertEqual(len(result["xg_audit_rows"]), 5)
        self.assertAlmostEqual(result["xg_audit_rows"][0]["shotmap_xg_home"], 0.2)
        self.assertAlmostEqual(result["xg_audit_rows"][0]["shotmap_xg_away"], 0.4)
        self.assertAlmostEqual(result["xg_audit_rows"][0]["absolute_difference"], 1.3)
        self.assertAlmostEqual(result["xg_abs_diff_sum"], 6.5)
        self.assertEqual(len(mocked.call_args_list), 35)
        event_calls = [call.args[0] for call in mocked.call_args_list if call.args[0].startswith("/events/?")]
        self.assertEqual(len(event_calls), 5)
        league_calls = [call.args[0] for call in mocked.call_args_list if call.args[0].startswith("/leagues/?")]
        self.assertEqual(len(league_calls), 5)
        self.assertTrue(all("country=" in url for url in league_calls))
        self.assertTrue(all("status=" not in url for url in event_calls))

    def test_xg_extractors_preserve_missing_and_reconcile(self):
        self.assertAlmostEqual(
            bc.match_level_xg({"stats": {"home": {"xg": 1.1}, "away": {"xg": 0.8}}}),
            1.9,
        )
        total, count = bc.shotmap_xg([{"xg": 0.2}, {"expected_goals": 0.4}, {"xg": None}])
        self.assertAlmostEqual(total, 0.6)
        self.assertEqual(count, 2)
        self.assertIsNone(bc.match_level_xg({"stats": {"home": {"xg": 1.0}, "away": {}}}))
        self.assertEqual(bc.shotmap_xg([{"xg": None}]), (None, 0))

    def test_xg_provenance_separates_measured_estimated_and_shootout(self):
        match = bc.match_level_xg_details({
            "stats": {
                "home": {"xg": {"actual": 1.2, "estimated": False}},
                "away": {"xg": {"actual": 0.7, "estimated": True}},
            }
        })
        self.assertAlmostEqual(match["total"], 1.9)
        self.assertFalse(match["measured"])
        self.assertEqual(match["estimated_sides"], 1)
        shots = bc.shotmap_xg_details([
            {"xg": 0.2, "xg_estimated": False},
            {"xg": 0.4, "xg_estimated": True},
            {"xg": 0.8, "xg_estimated": False, "sit": "shootout"},
            {"xg": None, "xg_estimated": None},
        ])
        self.assertAlmostEqual(shots["total"], 0.6)
        self.assertEqual(shots["measured_count"], 1)
        self.assertEqual(shots["estimated_count"], 1)
        self.assertEqual(shots["shootout_count"], 1)
        self.assertEqual(shots["unknown_flag_count"], 0)

    def test_team_id_resolution_uses_numeric_ids_only(self):
        self.assertEqual(
            bc.get_team_id({"home_team_id": 10}, {}, "home"),
            "10",
        )
        self.assertEqual(
            bc.get_team_id({}, {"away_team": {"id": 22, "name": "Away FC"}}, "away"),
            "22",
        )
        self.assertEqual(
            bc.get_team_id({}, {"home": {"id": 33, "name": "Home FC"}}, "home"),
            "33",
        )
        self.assertIsNone(bc.get_team_id({"home": "Home FC"}, {}, "home"))

    def test_items_accepts_squad_and_players_wrappers(self):
        self.assertEqual(bc.items({"data": {"squad": [{"id": 1}]}}), [{"id": 1}])
        self.assertEqual(bc.items({"players": [{"id": 2}]}), [{"id": 2}])

    def test_nested_data_squad_availability_is_counted(self):
        summary = bc.summarize_squad_availability({
            "data": {"squad": [
                {"availability": "injured", "injury_type": "Hamstring"},
                {"availability": "available"},
            ]}
        })
        self.assertEqual(summary["players"], 2)
        self.assertEqual(summary["injured"], 1)
        self.assertEqual(summary["available"], 1)

    def test_empty_squad_is_not_counted_as_availability_coverage(self):
        self.assertEqual(bc.summarize_squad_availability({"results": []})["players"], 0)

    def test_squad_availability_preserves_unknown_and_distinguishes_statuses(self):
        summary = bc.summarize_squad_availability({
            "results": [
                {"availability": "injured", "injury_type": "Knee Injury",
                 "injury_expected_return": "2027-01-15"},
                {"availability": "doubtful"},
                {"availability": "suspended"},
                {"availability": "available"},
                {"availability": None},
                {},
            ]
        })
        self.assertEqual(summary["players"], 6)
        self.assertEqual(summary["injured"], 1)
        self.assertEqual(summary["doubtful"], 1)
        self.assertEqual(summary["suspended"], 1)
        self.assertEqual(summary["available"], 1)
        self.assertEqual(summary["unknown"], 2)
        self.assertEqual(summary["injury_type_present"], 1)
        self.assertEqual(summary["expected_return_present"], 1)

    def test_xg_per_minute_and_duplicate_shot_audits(self):
        minute = bc.xg_per_minute_totals({
            "xg_per_minute": [
                {"xg_home": 0.2, "xg_away": 0.1},
                {"xg_home": 0.3, "xg_away": 0.4},
            ]
        })
        self.assertAlmostEqual(minute["home"], 0.5)
        self.assertAlmostEqual(minute["away"], 0.5)
        self.assertAlmostEqual(minute["total"], 1.0)
        self.assertIsNone(bc.xg_per_minute_totals({})["total"])
        duplicate = bc.shotmap_xg_details([
            {"xg": 0.2, "xg_estimated": False, "home": True, "min": 10, "player_id": 5},
            {"xg": 0.3, "xg_estimated": False, "home": True, "min": 10, "player_id": 5},
        ])
        self.assertEqual(duplicate["duplicate_shot_rows"], 1)
        self.assertEqual(duplicate["duplicate_shot_keys"], 1)
        self.assertAlmostEqual(duplicate["duplicate_shot_xg_sum"], 0.3)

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
