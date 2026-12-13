import unittest
from datetime import datetime, timezone
from openfootball_collector import LEAGUES, extract_full_time_score, assess_source_freshness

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


    def test_source_freshness_uses_upstream_commit_time(self):
        now=datetime(2026,12,13,tzinfo=timezone.utc)
        fresh=assess_source_freshness("2026-12-12T00:00:00Z",now)
        stale=assess_source_freshness("2026-09-22T09:33:49Z",now)
        unknown=assess_source_freshness(None,now)
        self.assertEqual(fresh["status"],"FRESH")
        self.assertEqual(stale["status"],"STALE")
        self.assertEqual(unknown["status"],"UNKNOWN")
        self.assertGreater(stale["age_hours"],72)

if __name__=="__main__": unittest.main()
