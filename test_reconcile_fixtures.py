import unittest
from reconcile_fixtures import norm

class ReconcileTests(unittest.TestCase):
    def test_accents_and_punctuation(self):
        self.assertEqual(norm("Atlético-Madrid"),"atleticomadrid")
    def test_casefold(self):
        self.assertEqual(norm("Man City"),norm("MAN CITY"))

if __name__=="__main__": unittest.main()
