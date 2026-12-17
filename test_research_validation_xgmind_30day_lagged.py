import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from research_validation_xgmind_30day_lagged import (
    evaluate_lagged, load_crosscheck_rows, load_xgmind_history,
)


class XGMindThirtyDayLaggedTests(unittest.TestCase):
    def setUp(self):
        self.form=[]
        self.xg=[]
        prior=[
            ("2025-08-01","A","B",2,0,1.8,0.4),
            ("2025-08-08","C","A",1,1,0.8,1.2),
            ("2025-08-15","B","C",0,2,0.3,1.9),
            ("2025-08-22","A","D",1,0,1.4,0.5),
            ("2025-08-29","D","B",0,1,0.4,1.1),
            ("2025-09-05","C","D",2,1,1.6,0.9),
            ("2025-09-12","B","A",1,2,0.7,1.5),
            ("2025-09-19","D","C",0,1,0.5,1.0),
            ("2025-09-26","A","C",2,1,1.7,0.8),
            ("2025-10-03","B","D",1,0,1.3,0.6),
            ("2025-10-10","C","A",1,2,0.9,1.6),
        ]
        for day,h,a,hg,ag,hxg,axg in prior:
            d=date.fromisoformat(day)
            base={"date":d,"league":"Premier League","home":h,"away":a,
                  "home_key":h.lower(),"away_key":a.lower(),"hg":hg,"ag":ag}
            self.form.append(base)
            self.xg.append({**base,"hxg":hxg,"axg":axg,
                            "xg_available_date":d+timedelta(days=30)})
        self.target={"date":date(2026,8,1),"league":"Premier League",
                     "home":"A","away":"B","home_key":"a","away_key":"b",
                     "hg":1,"ag":0,"hxg":999.0,"axg":999.0}
        self.form.append(self.target)

    def test_xg_history_only_uses_rows_past_30_day_publication_delay(self):
        d=date(2026,7,12)
        recent={"date":d,"league":"Premier League","home":"A","away":"B",
                "home_key":"A","away_key":"B","hg":5,"ag":0,"hxg":9.0,"axg":0.0,
                "xg_available_date":d+timedelta(days=30)}
        details=evaluate_lagged(self.form,self.xg+[recent],date(2026,7,1),date(2026,8,1))
        self.assertEqual(len(details["xg"]),1)
        self.assertEqual(len(details["harman50"]),1)

    def test_target_match_xg_is_never_used_to_predict_itself(self):
        same_day={**self.target,"hxg":0.0,"axg":0.0,
                  "xg_available_date":date(2026,7,1)}
        a=evaluate_lagged(self.form,self.xg,date(2026,7,1),date(2026,8,1))
        b=evaluate_lagged(self.form,self.xg+[same_day],date(2026,7,1),date(2026,8,1))
        self.assertEqual(a["xg"][0]["log_loss"],b["xg"][0]["log_loss"])

    def test_same_day_xg_history_is_excluded(self):
        d=date(2026,8,1)
        same_day={**self.target,"date":d,"xg_available_date":date(2026,7,1)}
        details=evaluate_lagged(self.form,self.xg+[same_day],date(2026,7,1),d)
        self.assertEqual(len(details["xg"]),1)

    def test_xgmind_rows_crosscheck_prior_with_full_openfootball_and_current_with_workbook(self):
        with tempfile.TemporaryDirectory() as tmp:
            openfootball=Path(tmp)/"openfootball.csv"
            xgmind=Path(tmp)/"xgmind.csv"
            with openfootball.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=["date","league","home","away","home_goals","away_goals"])
                w.writeheader()
                w.writerow({"date":"2025-08-01","league":"Premier League","home":"A","away":"B","home_goals":2,"away_goals":0})
                w.writerow({"date":"2025-08-02","league":"Premier League","home":"A","away":"B","home_goals":1,"away_goals":0})
            fields=["match_id","match_date","league","country","home_team","away_team",
                    "home_score","away_score","xg_home","xg_away","data_provider"]
            with xgmind.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
                w.writerow({"match_id":"old1","match_date":"2025-08-01","league":"Premier League","country":"England",
                    "home_team":"A","away_team":"B","home_score":2,"away_score":0,"xg_home":1.2,"xg_away":0.4,"data_provider":"https://xgmind.com"})
                w.writerow({"match_id":"new1","match_date":"2026-08-01","league":"Premier League","country":"England",
                    "home_team":"A","away_team":"B","home_score":1,"away_score":0,"xg_home":1.1,"xg_away":0.3,"data_provider":"https://xgmind.com"})
                w.writerow({"match_id":"bad1","match_date":"2025-08-02","league":"Premier League","country":"England",
                    "home_team":"A","away_team":"B","home_score":9,"away_score":0,"xg_home":2.0,"xg_away":0.2,"data_provider":"https://xgmind.com"})
            aliases={}
            crosscheck,meta=load_crosscheck_rows(openfootball,[self.target],aliases,date(2026,7,1))
            accepted,audit=load_xgmind_history(xgmind,aliases,crosscheck,date(2026,7,1))
            self.assertEqual(len(accepted),2)
            self.assertEqual({r["source_match_id"] for r in accepted},{"old1","new1"})
            self.assertEqual(audit["accepted_rows"],2)
            self.assertEqual(audit["quarantined"]["SCORE_MISMATCH"],1)
            self.assertEqual(meta["openfootball_rows"],2)
            self.assertEqual(meta["current_workbook_rows"],1)


if __name__=="__main__":
    unittest.main()
