import unittest
from datetime import date
from audit_live_fixture_history import assess_fixture_history

class LiveFixtureHistoryTests(unittest.TestCase):
    def rows(self, null_xg=False):
        out=[]
        for i in range(10):
            d=date(2026,11,20+i)
            out.append({"league":"Premier League","date":d,"home":"A","away":"B",
              "home_key":"a","away_key":"b","hxg":None if null_xg and i>=7 else 1.2,"axg":0.8})
        return out

    def test_ready_when_both_teams_have_ten_recent_prior_matches(self):
        r=assess_fixture_history(self.rows(),"Premier League","a","b",date(2026,12,12))
        self.assertTrue(r["form_ready"])
        self.assertTrue(r["xg_ready"])
        self.assertEqual(r["status"],"READY_FORM_XG_HARMAN50")

    def test_recent_supplemental_rows_unlock_form_but_not_xg(self):
        r=assess_fixture_history(self.rows(null_xg=True),"Premier League","a","b",date(2026,12,12))
        self.assertTrue(r["form_ready"])
        self.assertFalse(r["xg_ready"])
        self.assertEqual(r["status"],"READY_FORM_ONLY")

    def test_stale_history_blocks_all_arms(self):
        rows=self.rows()
        for x in rows: x["date"]=date(2026,10,1)
        r=assess_fixture_history(rows,"Premier League","a","b",date(2026,12,12))
        self.assertFalse(r["form_ready"])
        self.assertFalse(r["xg_ready"])
        self.assertEqual(r["status"],"STALE_TEAM_HISTORY")

    def test_same_day_match_is_excluded(self):
        rows=self.rows()
        rows.append({"league":"Premier League","date":date(2026,12,12),"home":"A","away":"B",
          "home_key":"a","away_key":"b","hxg":1.0,"axg":1.0})
        r=assess_fixture_history(rows,"Premier League","a","b",date(2026,12,12))
        self.assertEqual(r["home_prior_matches"],10)
        self.assertEqual(r["away_prior_matches"],10)

    def test_different_league_history_is_excluded(self):
        rows=self.rows()
        rows.extend([{**x,"league":"La Liga"} for x in self.rows()])
        r=assess_fixture_history(rows,"Premier League","a","b",date(2026,12,12))
        self.assertEqual(r["home_prior_matches"],10)
        self.assertEqual(r["away_prior_matches"],10)

if __name__=="__main__": unittest.main()
