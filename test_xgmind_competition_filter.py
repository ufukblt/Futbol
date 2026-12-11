import tempfile,unittest
from pathlib import Path
from xgmind_competition_filter import classify_xgmind_rows,load_rosters
class CompetitionFilterTests(unittest.TestCase):
 def test_rejects_same_label_other_country_teams(self):
  rows=[{"match_id":"1","league":"Serie A","home_team":"Inter","away_team":"Milan"},
        {"match_id":"2","league":"Serie A","home_team":"Flamengo","away_team":"Santos"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Serie A":{"inter","milan","juventus"}})
  self.assertEqual([x["match_id"] for x in accepted],["1"])
  self.assertEqual([x["match_id"] for x in rejected],["2"])
 def test_both_teams_must_be_in_roster(self):
  rows=[{"match_id":"3","league":"Bundesliga","home_team":"Bayern","away_team":"Red Bull Salzburg"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Bundesliga":{"bayern","dortmund"}})
  self.assertEqual(accepted,[]); self.assertEqual(len(rejected),1)
 def test_unknown_competition_rejected(self):
  rows=[{"match_id":"4","league":"Unknown","home_team":"A","away_team":"B"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Premier League":{"a","b"}})
  self.assertFalse(accepted); self.assertEqual(len(rejected),1)
if __name__=="__main__":unittest.main()
