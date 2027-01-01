import unittest

from the_open_model_elo_backtest import aggregate, build_elo_map, normalize_team


class EloBacktestTests(unittest.TestCase):
    def test_team_normalization_is_strict_and_deterministic(self):
        self.assertEqual(normalize_team("Paris SG"), "parissg")
        self.assertEqual(normalize_team("Paris-SG"), "parissg")
        self.assertNotEqual(normalize_team("Bilbao"), normalize_team("Athletic Bilbao"))

    def test_elo_map_uses_only_supplied_league(self):
        snapshot = {"leagues": {"serie-a": [{"club": "Inter", "elo": 1900.0}]}}
        self.assertEqual(build_elo_map(snapshot, "serie-a"), {"inter": 1900.0})

    def test_duplicate_normalized_names_are_rejected(self):
        snapshot = {"leagues": {"serie-a": [
            {"club": "Paris SG", "elo": 1800}, {"club": "Paris-SG", "elo": 1810}
        ]}}
        with self.assertRaises(ValueError):
            build_elo_map(snapshot, "serie-a")

    def test_aggregate_excludes_five_plus_from_exact_metrics(self):
        items = [
            {"exact_available": True, "top1_exact": True, "top3_exact": True, "top5_exact": True,
             "within_one_goal": True, "goal_abs_error_home": 0.2, "goal_abs_error_away": 0.3,
             "scoreline_nll": 1.2},
            {"exact_available": False, "top1_exact": False, "top3_exact": False, "top5_exact": False,
             "within_one_goal": None, "goal_abs_error_home": 0.4, "goal_abs_error_away": 0.5,
             "scoreline_nll": None},
        ]
        result = aggregate(items)
        self.assertEqual(result["n"], 2)
        self.assertEqual(result["exact_score_n"], 1)
        self.assertEqual(result["top1_exact_accuracy"], 1.0)
        self.assertEqual(result["within_one_goal_n"], 1)
        self.assertEqual(result["within_one_goal_accuracy"], 1.0)
        self.assertAlmostEqual(result["goal_mae_home"], 0.3)


if __name__ == "__main__":
    unittest.main()
