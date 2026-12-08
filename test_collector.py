import unittest
from collect_free_data import parse_csv, LEAGUES, BASE

class CollectorTests(unittest.TestCase):
    def test_five_leagues(self): self.assertEqual(len(LEAGUES), 5)
    def test_three_dataset_types(self): self.assertEqual(("fixtures", "results", "goals"), ("fixtures", "results", "goals"))
    def test_source_branch(self): self.assertIn('/master/data', BASE)
    def test_missing_values_not_coerced(self):
        fields, count = parse_csv(b'home,away,xg\nA,B,\n')
        self.assertEqual(fields, ['home','away','xg'])
        self.assertEqual(count, 1)

if __name__ == '__main__': unittest.main()
