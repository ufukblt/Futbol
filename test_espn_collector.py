import unittest
from collect_espn_scoreboard import normalize_event, LEAGUES, DAYS_AHEAD

class ESPNCollectorTests(unittest.TestCase):
    def test_five_leagues(self): self.assertEqual(len(LEAGUES),5)
    def test_window(self): self.assertEqual(DAYS_AHEAD+1,15)
    def test_event_normalization(self):
        e={"id":"123","name":"Home v Away","date":"2026-12-09T18:00Z",
           "status":{"type":{"name":"STATUS_SCHEDULED","state":"pre","completed":False}},
           "competitions":[{"competitors":[
             {"homeAway":"home","team":{"id":"1","displayName":"Home"}},
             {"homeAway":"away","team":{"id":"2","displayName":"Away"}}]}]}
        row=normalize_event(e,"Premier League","eng.1")
        self.assertEqual(row["event_id"],"123")
        self.assertEqual(row["teams"][0]["team"],"Home")
        self.assertIsNone(row.get("xg"))
        self.assertNotIn("lineup",row)

if __name__=="__main__": unittest.main()
