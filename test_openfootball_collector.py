import unittest
from openfootball_collector import LEAGUES

class OpenFootballCollectorTests(unittest.TestCase):
    def test_five_major_leagues_have_distinct_source_files(self):
        self.assertEqual(len(LEAGUES),5)
        self.assertEqual(len(set(LEAGUES.values())),5)
        self.assertEqual(set(LEAGUES.values()),{"en.1.json","es.1.json","de.1.json","it.1.json","fr.1.json"})

if __name__=="__main__": unittest.main()
