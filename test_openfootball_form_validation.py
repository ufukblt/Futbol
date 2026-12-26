import csv,tempfile,unittest
from datetime import date,timedelta
from pathlib import Path
from offline_model_engine import evaluate
from research_validation import chronological_windows as reference_chronological_windows
from validate_openfootball_form_history import validate,load_results,LEAGUES,evaluate_form_only,chronological_windows

class OpenFootballFormValidationTests(unittest.TestCase):
    def test_five_league_fixture_cohort_partitions_without_same_day_splits(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"matches.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["date","league","home","away","home_goals","away_goals"])
                for league in LEAGUES:
                    for day in range(1,91):
                        match_date=(date(2025,8,1)+timedelta(days=day-1)).isoformat()
                        w.writerow([match_date,league,f"{league} Team A",f"{league} Team B",2,1])
                        w.writerow([match_date,league,f"{league} Team C",f"{league} Team D",1,1])
            result=validate(p,minimum=5)
            self.assertTrue(result["historical_three_window_gate"], result["partition"])
            self.assertFalse(result["partition"]["same_day_fixtures_split"])
            self.assertEqual(result["matches_loaded"],900)

    def test_awarded_results_are_excluded_from_form_history(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"matches.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["date","league","home","away","home_goals","away_goals","result_status"])
                for league in LEAGUES:
                    for day in range(1,11):
                        match_date=(date(2025,8,1)+timedelta(days=day-1)).isoformat()
                        w.writerow([match_date,league,"Team A","Team B",1,0,"FINAL"])
                    w.writerow([(date(2025,8,11)).isoformat(),league,"Team A","Team B",0,2,"AWARDED"])
            rows,audit=load_results(p,with_audit=True)
            self.assertEqual(len(rows),50)
            self.assertEqual(audit["source_rows"],55)
            self.assertEqual(audit["matches_excluded_awarded"],5)
            self.assertEqual(audit["matches_excluded_unverified_result_status"],0)
            result=validate(p,minimum=1)
            self.assertEqual(result["matches_loaded"],50)
            self.assertEqual(result["matches_excluded_awarded"],5)

    def test_missing_league_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"matches.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["date","league","home","away","home_goals","away_goals"])
                w.writerow(["2025-08-01","Premier League","A","B",1,0])
            with self.assertRaises(ValueError): validate(p)

    def test_fast_form_evaluation_matches_existing_engine(self):
        rows=[]
        pairings=[[("A","B"),("C","D")],[("A","C"),("B","D")],[("A","D"),("B","C")]]
        for league in LEAGUES:
            for day in range(15):
                match_date=date(2025,8,1)+timedelta(days=day)
                for index,(home,away) in enumerate(pairings[day%3]):
                    hg=(day+index)%4
                    ag=(day+2*index)%3
                    rows.append({"date":match_date,"league":league,"home":home,"away":away,
                        "home_key":home.lower(),"away_key":away.lower(),"hg":hg,"ag":ag,
                        "hxg":None,"axg":None})
        rows.sort(key=lambda x:(x["date"],x["league"],x["home"],x["away"]))
        expected_summary,expected_details=evaluate(rows)
        actual_summary,actual_details=evaluate_form_only(rows)
        self.assertEqual(actual_summary["form"],expected_summary["form"])
        self.assertEqual(actual_details["form"],expected_details["form"])

    def test_prefix_sum_partitioner_matches_reference_and_keeps_dates_intact(self):
        form=[]
        for league in LEAGUES:
            for day in range(90):
                match_date=(date(2025,8,1)+timedelta(days=day)).isoformat()
                form.append({"date":match_date,"league":league,"home":f"{league} A","away":f"{league} B"})
                form.append({"date":match_date,"league":league,"home":f"{league} C","away":f"{league} D"})
        details={"form":form}
        expected=reference_chronological_windows(details,LEAGUES,minimum=5)
        actual=chronological_windows(details,LEAGUES,minimum=5)
        self.assertEqual(actual,expected)

if __name__=="__main__": unittest.main()
