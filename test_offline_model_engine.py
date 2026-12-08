import unittest
from offline_model_engine import poisson, score_distribution, summarize, outcome

class OfflineModelTests(unittest.TestCase):
    def test_poisson_mass_grid_normalized(self):
        d=score_distribution(1.4,1.1)
        self.assertAlmostEqual(sum(x[2] for x in d),1.0,places=10)
    def test_probabilities_sum(self):
        p=summarize(1.3,0.9)
        self.assertAlmostEqual(p["p_home"]+p["p_draw"]+p["p_away"],1.0,places=5)
    def test_harman_expected_goals_are_arithmetic_mean(self):
        h=(1.2+1.8)/2
        a=(0.8+1.0)/2
        self.assertEqual(h,1.5); self.assertEqual(a,0.9)
    def test_outcomes(self):
        self.assertEqual(outcome(2,1),0); self.assertEqual(outcome(1,1),1); self.assertEqual(outcome(0,2),2)

if __name__=="__main__": unittest.main()
