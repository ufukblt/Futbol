import unittest
from audit_openmatchday_stats_coverage import audit_rows

class OpenMatchdayCoverageTests(unittest.TestCase):
 def test_field_coverage_counts_nulls_as_missing(self):
  r=audit_rows([{"home_shots":"10","away_shots":""},{"home_shots":"","away_shots":"5"}])
  self.assertEqual(r["rows"],2)
  self.assertEqual(r["fields"]["home_shots"]["present"],1)
  self.assertEqual(r["fields"]["home_shots"]["missing"],1)
  self.assertEqual(r["fields"]["away_shots"]["coverage_pct"],50.0)
 def test_empty_input_is_not_zero_percent(self):
  r=audit_rows([])
  self.assertIsNone(r["fields"]["home_shots"]["coverage_pct"])
if __name__=="__main__": unittest.main()
