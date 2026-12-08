import unittest
from collect_espn_summaries import WINDOW_HOURS

class SummaryCollectorTests(unittest.TestCase):
    def test_short_horizon(self):
        self.assertEqual(WINDOW_HOURS,72)

if __name__=="__main__": unittest.main()
