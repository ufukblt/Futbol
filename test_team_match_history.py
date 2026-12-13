import unittest
from team_match_history import build_team_history_features


class TeamMatchHistoryTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = []
        self.observations = []
        sha = "a" * 64
        for i in range(5):
            day = 10 + i
            self.fixtures.append({
                "match_key": f"A{i}", "league": "Premier League",
                "kickoff_utc": f"2026-12-{day:02d}T15:00:00Z",
                "home_team": "Team A", "away_team": f"Opponent A{i}",
                "is_completed": "true", "match_status": "COMPLETED"
            })
            self.fixtures.append({
                "match_key": f"B{i}", "league": "Premier League",
                "kickoff_utc": f"2026-12-{day:02d}T17:00:00Z",
                "home_team": f"Opponent B{i}", "away_team": "Team B",
                "is_completed": "true", "match_status": "COMPLETED"
            })
            for key, hg, ag in ((f"A{i}", i + 1, 0), (f"B{i}", 0, i + 2)):
                for field, value in (("home_goals", hg), ("away_goals", ag)):
                    self.observations.append({
                        "match_key": key, "source": "open-matchday",
                        "field": field, "value": str(value),
                        "observed_at_utc": "2026-12-19T20:00:00Z",
                        "evidence_status": "COMPLETED_MATCH_STAT",
                        "snapshot_sha256": sha
                    })
        self.target = {
            "match_key": "TARGET", "league": "Premier League",
            "kickoff_utc": "2026-12-20T15:00:00Z",
            "home_team": "Team A", "away_team": "Team B"
        }

    def test_last5_venue_splits_goals_and_rest_days(self):
        result = build_team_history_features(
            self.target, self.fixtures, self.observations, "2026-12-19T23:00:00Z")
        self.assertTrue(result["home"]["last5"]["complete"])
        self.assertEqual(result["home"]["last5"]["goals_for_avg"], 3.0)
        self.assertEqual(result["home"]["last5"]["goals_against_avg"], 0.0)
        self.assertTrue(result["home"]["home_last5"]["complete"])
        self.assertTrue(result["away"]["away_last5"]["complete"])
        self.assertFalse(result["home"]["home_last10"]["complete"])
        self.assertFalse(result["away"]["away_last10"]["complete"])
        self.assertEqual(result["home"]["home_last10"]["sample_count"], 5)
        self.assertIsNone(result["home"]["home_last10"]["goals_for_avg"])
        self.assertAlmostEqual(result["home"]["rest_days"], 6.0)
        self.assertAlmostEqual(result["away"]["rest_days"], 5.9166667, places=5)
        self.assertFalse(result["model_eligible"])
        self.assertEqual(result["eligibility_status"], "RESEARCH_ONLY_RESTRICTED_SOURCE")

    def test_last10_is_not_filled_when_only_five_prior_matches_exist(self):
        result = build_team_history_features(
            self.target, self.fixtures, self.observations, "2026-12-19T23:00:00Z")
        self.assertFalse(result["home"]["last10"]["complete"])
        self.assertEqual(result["home"]["last10"]["goals_for_avg"], None)
        self.assertEqual(result["home"]["last10"]["sample_count"], 5)

    def test_future_match_and_late_captured_observations_are_excluded(self):
        fixtures = list(self.fixtures) + [{
            "match_key": "LATE", "league": "Premier League",
            "kickoff_utc": "2026-12-19T18:00:00Z",
            "home_team": "Team A", "away_team": "Team B",
            "is_completed": "true", "match_status": "COMPLETED"
        }, {
            "match_key": "FUTURE", "league": "Premier League",
            "kickoff_utc": "2026-12-21T18:00:00Z",
            "home_team": "Team A", "away_team": "Team B",
            "is_completed": "true", "match_status": "COMPLETED"
        }]
        observations = list(self.observations)
        for key in ("LATE", "FUTURE"):
            for field, value in (("home_goals", "99"), ("away_goals", "99")):
                observations.append({
                    "match_key": key, "source": "open-matchday", "field": field,
                    "value": value, "observed_at_utc": "2026-12-20T00:00:00Z",
                    "evidence_status": "COMPLETED_MATCH_STAT",
                    "snapshot_sha256": "b" * 64
                })
        result = build_team_history_features(
            self.target, fixtures, observations, "2026-12-19T23:00:00Z")
        self.assertEqual(result["home"]["last5"]["goals_for_avg"], 3.0)
        self.assertEqual(result["away"]["last5"]["goals_against_avg"], 0.0)


    def test_match_kicked_off_after_prediction_cutoff_is_excluded_even_if_captured_early(self):
        fixtures = list(self.fixtures) + [{
            "match_key": "NOT_YET_PLAYED", "league": "Premier League",
            "kickoff_utc": "2026-12-19T23:30:00Z",
            "home_team": "Team A", "away_team": "Team B",
            "is_completed": "true", "match_status": "COMPLETED"
        }]
        observations = list(self.observations)
        for field, value in (("home_goals", "99"), ("away_goals", "99")):
            observations.append({
                "match_key": "NOT_YET_PLAYED", "source": "open-matchday",
                "field": field, "value": value,
                "observed_at_utc": "2026-12-19T22:00:00Z",
                "evidence_status": "COMPLETED_MATCH_STAT",
                "snapshot_sha256": "c" * 64
            })
        result = build_team_history_features(
            self.target, fixtures, observations, "2026-12-19T23:00:00Z")
        self.assertEqual(result["home"]["last5"]["goals_for_avg"], 3.0)
        self.assertEqual(result["away"]["last5"]["goals_against_avg"], 0.0)

    def test_missing_score_pair_is_not_converted_to_zero(self):
        observations = [row for row in self.observations
                        if not (row["match_key"] == "A4" and row["field"] == "away_goals")]
        result = build_team_history_features(
            self.target, self.fixtures, observations, "2026-12-19T23:00:00Z")
        self.assertEqual(result["home"]["last5"]["sample_count"], 4)
        self.assertFalse(result["home"]["last5"]["complete"])
        self.assertIsNone(result["home"]["last5"]["goals_for_avg"])

    def test_cutoff_must_precede_target_kickoff(self):
        with self.assertRaisesRegex(ValueError, "before target kickoff"):
            build_team_history_features(
                self.target, self.fixtures, self.observations, "2026-12-20T15:00:00Z")


if __name__ == "__main__":
    unittest.main()
