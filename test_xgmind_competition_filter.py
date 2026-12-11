import tempfile,unittest
from pathlib import Path
from xgmind_competition_filter import classify_xgmind_rows,load_rosters,load_aliases
class CompetitionFilterTests(unittest.TestCase):
 def test_rejects_same_label_other_country_teams(self):
  rows=[{"match_id":"1","season_year":"2026","league":"Serie A","home_team":"Inter","away_team":"Milan"},
        {"match_id":"2","season_year":"2026","league":"Serie A","home_team":"Flamengo","away_team":"Santos"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Serie A":{"inter","milan","juventus"}})
  self.assertEqual([x["match_id"] for x in accepted],["1"])
  self.assertEqual([x["match_id"] for x in rejected],["2"])
 def test_both_teams_must_be_in_roster(self):
  rows=[{"match_id":"3","season_year":"2026","league":"Bundesliga","home_team":"Bayern","away_team":"Red Bull Salzburg"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Bundesliga":{"bayern","dortmund"}})
  self.assertEqual(accepted,[]); self.assertEqual(len(rejected),1)
 def test_explicit_alias_accepts_known_name_variant(self):
  rows=[{"match_id":"5","season_year":"2026","league":"Premier League","home_team":"Manchester United","away_team":"Aston Villa"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Premier League":{"man utd","aston villa"}},{("Premier League","manchester united"):"man utd"})
  self.assertEqual(len(accepted),1); self.assertEqual(rejected,[])
 def test_aliases_are_league_scoped(self):
  rows=[{"match_id":"6","season_year":"2026","league":"Serie A","home_team":"Inter","away_team":"Juventus"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Serie A":{"internazionale","juventus"}},{("Premier League","inter"):"internazionale"})
  self.assertEqual(accepted,[]); self.assertEqual(len(rejected),1)
 def test_previous_season_rows_are_not_admitted_to_current_roster(self):
  rows=[{"match_id":"7","season_year":"2025","league":"Premier League","home_team":"Arsenal","away_team":"Chelsea"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Premier League":{"arsenal","chelsea"}},season_year="2026")
  self.assertEqual(accepted,[]); self.assertEqual(rejected[0]["reason"],"OUTSIDE_CANONICAL_SEASON_ROSTER")
 def test_unknown_competition_rejected(self):
  rows=[{"match_id":"4","season_year":"2026","league":"Unknown","home_team":"A","away_team":"B"}]
  accepted,rejected=classify_xgmind_rows(rows,{"Premier League":{"a","b"}})
  self.assertFalse(accepted); self.assertEqual(len(rejected),1)
if __name__=="__main__":unittest.main()
