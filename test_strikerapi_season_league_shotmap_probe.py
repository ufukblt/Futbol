import tempfile
import unittest
from pathlib import Path

from strikerapi_season_league_shotmap_probe import collect, shotmap_summary, COSTS


class StrikerApiSeasonLeagueShotmapProbeTests(unittest.TestCase):
    def make_caller(self,start_balance=59,empty=False,missing_header=False):
        balance={"value":start_balance};calls=[]
        def caller(endpoint,params,key):
            calls.append((endpoint,params))
            balance["value"]-=COSTS[endpoint]
            if endpoint=="get_data_status":
                payload={"data":{"datasets":[]}}
            else:
                shots=[] if empty else [
                    {"game_id":f"{params['league']}-g1","date":"2026-05-01","team_id":"t1","xg_point_in_time":0.2},
                    {"game_id":f"{params['league']}-g1","date":"2026-05-01","team_id":"t2","xg_point_in_time":0.1},
                ]
                payload={"data":{"model_version":"pit-scale-v2","shots":shots}}
            headers={} if missing_header else {"X-Credits-Remaining":str(balance["value"])}
            return payload,200,headers
        return caller,calls,balance

    def test_collects_five_league_shotmaps_with_reserve_and_no_team_filter(self):
        caller,calls,balance=self.make_caller()
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("key",Path(tmp),max_credits=51,reserve_credits=8,caller=caller)
            self.assertEqual(summary["snapshot_count"],6)
            self.assertEqual(summary["estimated_credits_used"],51)
            self.assertEqual(summary["provider_credits_remaining"],8)
            self.assertEqual(len(summary["league_stats"]),5)
            self.assertGreaterEqual(balance["value"],8)
            shot_calls=[x for x in calls if x[0]=="get_shot_map"]
            self.assertEqual(len(shot_calls),5)
            self.assertTrue(all("team" not in x[1] for x in shot_calls))
            self.assertTrue(all(x[1]["season"]==2025 and x[1]["include_shots"] for x in shot_calls))

    def test_empty_no_team_result_stops_after_first_league(self):
        caller,calls,_=self.make_caller(empty=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("key",Path(tmp),caller=caller)
            self.assertEqual(summary["stop_reason"],"NO_LEAGUE_WIDE_SHOT_ROWS_STOPPED")
            self.assertEqual(len(calls),2)
            self.assertEqual(summary["snapshot_count"],2)

    def test_missing_credit_header_stops_before_shotmap(self):
        caller,calls,_=self.make_caller(missing_header=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("key",Path(tmp),caller=caller)
            self.assertEqual(len(calls),1)
            self.assertEqual(summary["snapshot_count"],1)
            self.assertEqual(summary["stop_reason"],"CREDIT_HEADER_MISSING_STOPPED")

    def test_summary_counts_pit_xg_and_marks_2000_shot_cap(self):
        shots=[{"game_id":f"g{i//2}","team_id":f"t{i%2}","date":"2026-05-01","xg_point_in_time":0.1} for i in range(2000)]
        result=shotmap_summary({"data":{"shots":shots,"model_version":"pit-scale-v2"}})
        self.assertEqual(result["shots_returned"],2000)
        self.assertEqual(result["distinct_games"],1000)
        self.assertEqual(result["pit_xg_nonnull"],2000)
        self.assertTrue(result["is_capped"])


if __name__=="__main__":
    unittest.main()
