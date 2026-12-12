import csv, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import strikerapi_collector as sc

class StrikerCollectorTests(unittest.TestCase):
    def test_cost_guard_does_not_exceed_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league,home_team_id,away_team_id\n123,laliga,h1,a1\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{"games":[]}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",10,True,True,False,0)
                self.assertEqual(m["estimated_credits_used"],10)
                self.assertEqual(mocked.call_count,2)
                self.assertIn("budget_stop",m)
    def test_raw_payload_hash_is_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec=sc.persist(Path(tmp),"get_odds","g1",{"data":{"x":None}},200,{})
            saved=json.loads(Path(rec["path"]).read_text())
            self.assertIsNone(saved["data"]["x"])
            self.assertEqual(len(rec["sha256"]),64)
    def test_date_odds_snapshot_uses_one_ten_credit_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(sc,"post",return_value=({"data":{"games":[{"game_id":"g1"}]}},200,{})) as mocked:
                m=sc.collect_date("2026-12-13",Path(tmp)/"out","key",10)
                self.assertEqual(mocked.call_count,1)
                self.assertEqual(m["estimated_credits_used"],10)
                self.assertEqual(m["records"][0]["request_params"]["date"],"2026-12-13")
    def test_team_stats_and_shot_map_are_budgeted_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league,home_team_id,away_team_id\n123,laliga,Home FC,Away FC\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{"teams":[],"totals":{},"shots":[]}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",20,False,False,False,0,True,True,2026,5)
                self.assertEqual(mocked.call_count,3)
                self.assertEqual(m["estimated_credits_used"],20)
                endpoints=[x.args[0] for x in mocked.call_args_list]
                self.assertEqual(endpoints,["get_team_stats","get_team_stats","get_shot_map"])
    def test_data_status_is_budgeted_as_one_credit_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league\n123,laliga\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{"datasets":[]}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",6,False,False,False,0,False,False,None,5,True)
                self.assertEqual(mocked.call_count,2)
                self.assertEqual(mocked.call_args_list[0].args[0],"get_data_status")
                self.assertEqual(m["estimated_credits_used"],6)
    def test_premier_league_slug_is_broad_and_team_stats_are_not_mislabelled(self):
        self.assertEqual(sc.provider_league_slug("Premier League"),"soccer")
        self.assertEqual(sc.provider_league_slug("La Liga"),"laliga")
        self.assertTrue(sc.is_premier_league_scope("Premier League"))
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league,home_team_id,away_team_id\n123,Premier League,H1,A1\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",10,False,False,False,0,True,False,2026,5)
                self.assertEqual(mocked.call_count,1)
                self.assertEqual(mocked.call_args_list[0].args[0],"get_odds")
    def test_team_stats_include_premier_league_and_dedupe_teams(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text(
                "game_id,league,home_team_id,away_team_id\\n"
                "123,Premier League,team1,team2\\n"
                "124,Premier League,team1,team3\\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{"teams":[]}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",40,False,False,False,0,
                             include_team_stats=True,last=5)
                stats_calls=[x for x in mocked.call_args_list if x.args[0]=="get_team_stats"]
                self.assertEqual(len(stats_calls),3)
                self.assertTrue(all(x.args[1]["league"]=="soccer" for x in stats_calls))
                self.assertEqual(m["estimated_credits_used"],25)

    def test_availability_not_called_without_team_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league\n123,bundesliga\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",5,False,False,True,0)
                self.assertEqual(mocked.call_count,1)
                self.assertEqual(m["estimated_credits_used"],5)

if __name__=="__main__": unittest.main()
