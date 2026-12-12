import unittest
from openfootball_collector import LEAGUES, extract_full_time_score

class OpenFootballCollectorTests(unittest.TestCase):
    def test_five_major_leagues_have_distinct_source_files(self):
        self.assertEqual(len(LEAGUES),5)
        self.assertEqual(len(set(LEAGUES.values())),5)
        self.assertEqual(set(LEAGUES.values()),{"en.1.json","es.1.json","de.1.json","it.1.json","fr.1.json"})


    def test_extracts_only_valid_full_time_score(self):
        self.assertEqual(extract_full_time_score({"score":{"ht":[1,0],"ft":[2,1]}}),[2,1])
        self.assertIsNone(extract_full_time_score({"score":{"ht":[1,0]}}))
        self.assertIsNone(extract_full_time_score({"score":[0,0]}))
        self.assertIsNone(extract_full_time_score({"score":{"ft":[-1,2]}}))
        self.assertIsNone(extract_full_time_score({"score":{"ft":["2",1]}}))
        self.assertIsNone(extract_full_time_score({"score":{"ft":[True,1]}}))

if __name__=="__main__": unittest.main()
