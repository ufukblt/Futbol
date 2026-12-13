import unittest

from v26_team_strength_engine import (
    calibrate_1x2, fit_league, predict_fixture, score_distribution,
)


def sample_history():
    return [
        {"date":"2026-08-01","league":"L1","home":"H","away":"X","home_xg":1.8,"away_xg":0.7},
        {"date":"2026-08-03","league":"L1","home":"H","away":"Y","home_xg":1.4,"away_xg":0.9},
        {"date":"2026-08-05","league":"L1","home":"X","away":"A","home_xg":1.1,"away_xg":1.6},
        {"date":"2026-08-07","league":"L1","home":"Y","away":"A","home_xg":0.8,"away_xg":1.9},
        {"date":"2026-08-09","league":"L1","home":"A","away":"H","home_xg":1.2,"away_xg":1.3},
        {"date":"2026-08-11","league":"L1","home":"X","away":"H","home_xg":0.9,"away_xg":1.7},
        {"date":"2026-08-13","league":"L1","home":"A","away":"Y","home_xg":1.6,"away_xg":0.8},
        {"date":"2026-08-15","league":"L1","home":"Y","away":"X","home_xg":1.1,"away_xg":1.0},
    ]


class V26TeamStrengthEngineTests(unittest.TestCase):
    def test_fit_uses_ridge_attack_defence_and_returns_finite_parameters(self):
        model = fit_league(sample_history(), ridge=2.0)
        self.assertTrue(model["optimizer_success"])
        self.assertEqual(model["matches"], 8)
        self.assertTrue(all(abs(v) < 5 for v in model["attack"].values()))
        self.assertTrue(all(abs(v) < 5 for v in model["defence"].values()))

    def test_v26_target_venue_prediction_is_available_with_two_home_and_away_rows(self):
        prediction = predict_fixture(sample_history(), "L1", "H", "A", "2026-08-17", eligibility="target_venue")
        self.assertIsNotNone(prediction)
        self.assertEqual(prediction["home_prior_home_matches"], 2)
        self.assertEqual(prediction["away_prior_away_matches"], 2)
        self.assertEqual(prediction["history_matches"], 8)
        self.assertEqual(prediction["fit_cutoff_exclusive_utc_date"], "2026-08-17")

    def test_same_day_and_future_rows_cannot_change_prediction(self):
        history = sample_history()
        baseline = predict_fixture(history, "L1", "H", "A", "2026-08-17")
        history.extend([
            {"date":"2026-08-17","league":"L1","home":"H","away":"A","home_xg":5.0,"away_xg":0.0},
            {"date":"2026-08-18","league":"L1","home":"A","away":"H","home_xg":0.0,"away_xg":5.0},
        ])
        after = predict_fixture(history, "L1", "H", "A", "2026-08-17")
        self.assertAlmostEqual(baseline["lambda_home"], after["lambda_home"], places=12)
        self.assertAlmostEqual(baseline["lambda_away"], after["lambda_away"], places=12)

    def test_both_venues_gate_is_stricter_than_v26_target_venue_gate(self):
        history = [r for r in sample_history() if r["date"] != "2026-08-09"]
        v26 = predict_fixture(history, "L1", "H", "A", "2026-08-17", eligibility="target_venue")
        strict = predict_fixture(history, "L1", "H", "A", "2026-08-17", eligibility="both_venues")
        self.assertIsNotNone(v26)
        self.assertIsNone(strict)

    def test_missing_xg_rows_are_excluded_not_imputed_or_counted(self):
        history = sample_history()
        history.append({"date":"2026-08-16","league":"L1","home":"H","away":"A","home_xg":None,"away_xg":3.0})
        prediction = predict_fixture(history, "L1", "H", "A", "2026-08-17")
        self.assertIsNotNone(prediction)
        self.assertEqual(prediction["history_matches"], 8)
        self.assertEqual(prediction["excluded_missing_xg_history_rows"], 1)
        self.assertEqual(prediction["home_prior_home_matches"], 2)
        history.append({"date":"2026-08-16","league":"L1","home":"H","away":"A","home_xg":float("nan"),"away_xg":2.0})
        after_nan = predict_fixture(history, "L1", "H", "A", "2026-08-17")
        self.assertEqual(after_nan["history_matches"], 8)
        self.assertEqual(after_nan["excluded_missing_xg_history_rows"], 2)

    def test_score_grid_and_temperature_calibration_are_normalized(self):
        distribution = score_distribution(1.45, 1.1, max_goals=30)
        self.assertAlmostEqual(distribution["matrix_probability_sum"], 1.0, places=12)
        raw = distribution["1x2_raw"]
        self.assertAlmostEqual(sum(raw.values()), 1.0, places=12)
        calibrated = calibrate_1x2(raw, temperature=0.91)
        self.assertAlmostEqual(sum(calibrated.values()), 1.0, places=12)

    def test_bad_xg_and_bad_ridge_fail_closed(self):
        history = sample_history()
        history[0]["home_xg"] = -0.1
        with self.assertRaisesRegex(ValueError, "non-negative"):
            fit_league(history)
        with self.assertRaisesRegex(ValueError, "ridge"):
            fit_league(sample_history(), ridge=-1)


if __name__ == "__main__":
    unittest.main()