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
    def test_availability_not_called_without_team_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvp=Path(tmp)/"games.csv"
            csvp.write_text("game_id,league\n123,bundesliga\n",encoding="utf-8")
            with patch.object(sc,"post",return_value=({"data":{}},200,{})) as mocked:
                m=sc.collect(csvp,Path(tmp)/"out","key",5,False,False,True,0)
                self.assertEqual(mocked.call_count,1)
                self.assertEqual(m["estimated_credits_used"],5)

if __name__=="__main__": unittest.main()
