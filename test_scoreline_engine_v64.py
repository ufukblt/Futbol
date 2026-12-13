import math
import unittest

from scoreline_engine_v64 import scoreline_distribution, scoreline_metrics


class V64ScorelineEngineTests(unittest.TestCase):
    def test_probability_mass_and_market_marginals_are_consistent(self):
        for method in ("poisson", "dixon_coles", "bivariate_poisson"):
            result = scoreline_distribution(1.45, 1.10, method=method,
                                            rho=-0.05, shared_rate=0.15)
            self.assertAlmostEqual(result["matrix_probability_sum"], 1.0, places=10)
            self.assertAlmostEqual(sum(result["1x2"].values()), 1.0, places=10)
            self.assertAlmostEqual(result["over_2_5"] + result["under_2_5"], 1.0, places=10)
            self.assertAlmostEqual(sum(x["probability"] for x in result["top3_scores"]),
                                   result["top3_probability_sum"], places=12)
            self.assertAlmostEqual(sum(x["probability"] for x in result["top5_scores"]),
                                   result["top5_probability_sum"], places=12)

    def test_bivariate_poisson_preserves_marginal_expectations(self):
        result = scoreline_distribution(1.7, 1.2, method="bivariate_poisson",
                                         shared_rate=0.25, max_goals=16)
        matrix = result["score_matrix"]
        home_mean = sum(h * sum(row) for h,row in enumerate(matrix))
        away_mean = sum(a * matrix[h][a] for h in range(len(matrix))
                        for a in range(len(matrix[h])))
        self.assertAlmostEqual(home_mean, 1.7, delta=0.01)
        self.assertAlmostEqual(away_mean, 1.2, delta=0.01)

    def test_invalid_shared_rate_is_rejected(self):
        with self.assertRaises(ValueError):
            scoreline_distribution(1.0, 1.2, method="bivariate_poisson", shared_rate=1.1)

    def test_dixon_coles_negative_probability_is_rejected(self):
        with self.assertRaises(ValueError):
            scoreline_distribution(3.0, 3.0, method="dixon_coles", rho=1.0)

    def test_scoreline_metrics_report_exact_top3_top5_and_losses(self):
        prediction = scoreline_distribution(1.4, 0.9)
        metrics = scoreline_metrics(prediction, 1, 0)
        self.assertIn("exact_score_hit", metrics)
        self.assertIn("top3_score_hit", metrics)
        self.assertIn("top5_score_hit", metrics)
        self.assertTrue(math.isfinite(metrics["scoreline_negative_log_likelihood"]))

    def test_confidence_is_not_fabricated(self):
        result = scoreline_distribution(1.4, 0.9)
        self.assertEqual(result["calibration_status"], "NOT_ESTABLISHED")
        self.assertEqual(result["confidence_label"], "NOT_ASSIGNED")


if __name__ == "__main__":
    unittest.main()
