import csv,tempfile,unittest
from datetime import date,timedelta
from pathlib import Path
from validate_openfootball_form_history import validate,LEAGUES

class OpenFootballFormValidationTests(unittest.TestCase):
    def test_five_league_fixture_cohort_partitions_without_same_day_splits(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"matches.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["date","league","home","away","home_goals","away_goals"])
                for league in LEAGUES:
                    for day in range(1,91):
                        match_date=(date(2025,8,1)+timedelta(days=day-1)).isoformat()
                        w.writerow([match_date,league,f"{league} Club{day%8}",f"{league} Club{(day+3)%8}",1,0])
                    # Add repeated date fixtures; date-cluster assignment must keep them together.
                    w.writerow(["2025-10-30",league,f"{league} Club0",f"{league} Club3",0,0])
            result=validate(p,minimum=5)
            self.assertTrue(result["historical_three_window_gate"])
            self.assertFalse(result["partition"]["same_day_fixtures_split"])
            self.assertEqual(result["matches_loaded"],455)

    def test_missing_league_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"matches.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["date","league","home","away","home_goals","away_goals"])
                w.writerow(["2025-08-01","Premier League","A","B",1,0])
            with self.assertRaises(ValueError): validate(p)

if __name__=="__main__": unittest.main()
