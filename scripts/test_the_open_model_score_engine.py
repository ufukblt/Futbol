import unittest

from the_open_model_score_engine import expected_goals, poisson_pmf, score_grid


class TheOpenModelEngineTests(unittest.TestCase):
    def test_expected_goals_bounds(self):
        self.assertEqual(expected_goals(5000, 0), 3.5)
        self.assertEqual(expected_goals(0, 5000), 0.3)

    def test_poisson_pmf(self):
        self.assertAlmostEqual(poisson_pmf(0, 1.0), 0.36787944117144233, places=12)
        self.assertAlmostEqual(sum(poisson_pmf(k, 1.4) for k in range(30)), 1.0, places=10)

    def test_grid_normalizes_and_top_is_sorted(self):
        result = score_grid(1800, 1750)
        self.assertAlmostEqual(result["probability_sum"], 1.0, places=12)
        self.assertAlmostEqual(result["p_home"] + result["p_draw"] + result["p_away"], 1.0, places=12)
        probs = [x["probability"] for x in result["top_scores"]]
        self.assertEqual(probs, sorted(probs, reverse=True))
        self.assertTrue(all(0.0 <= p <= 1.0 for row in result["grid_0_to_5plus"] for p in row))
        five_plus = [x for x in result["top_scores"] if x["home_goals"] == 5 or x["away_goals"] == 5]
        self.assertTrue(all(x["bucketed_not_exact"] for x in five_plus))
        self.assertTrue(all(x["home_goals_label"] == "5+" if x["home_goals"] == 5 else x["home_goals_label"] == str(x["home_goals"]) for x in result["top_scores"]))

    def test_symmetric_ratings_are_home_favoured(self):
        result = score_grid(1800, 1800)
        self.assertGreater(result["p_home"], result["p_away"])
        self.assertGreater(result["lambda_home"], result["lambda_away"])


if __name__ == "__main__":
    unittest.main()
