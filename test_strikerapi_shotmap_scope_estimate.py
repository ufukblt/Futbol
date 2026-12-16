import unittest

from strikerapi_shotmap_scope_estimate import probe, summarize


class StrikerApiShotmapScopeEstimateTests(unittest.TestCase):
    def test_estimate_only_call_does_not_log_raw_payload(self):
        calls=[]
        def caller(endpoint,params,key):
            calls.append((endpoint,params))
            return {"data":{"estimated_credits":10}},200,{"X-Credits-Remaining":"59"}
        result=probe("key","Bundesliga",2025,caller)
        self.assertEqual(calls[0][0],"get_shot_map")
        self.assertTrue(calls[0][1]["estimate_only"])
        self.assertEqual(result["credits_remaining_header"],"59")
        self.assertTrue(result["estimate_only_response"])
        self.assertFalse(result["raw_payload_logged"])

    def test_summary_counts_pit_shots_and_match_coverage_without_exposing_rows(self):
        payload={"data":{"model_version":"pit-scale-v2","shot_coverage":"full","shots":[
            {"game_id":"g1","date":"2026-05-01","team_id":"t1","xg_point_in_time":0.2},
            {"game_id":"g1","date":"2026-05-01","team_id":"t2","xg_point_in_time":0.1},
            {"game_id":"g2","date":"2026-05-02","team_id":"t1","xg_point_in_time":None},
        ]}}
        result=summarize(payload)
        self.assertEqual(result["shots_returned"],3)
        self.assertEqual(result["distinct_games"],2)
        self.assertEqual(result["distinct_teams"],2)
        self.assertEqual(result["pit_xg_nonnull"],2)
        self.assertNotIn("shots",result)


if __name__=="__main__":
    unittest.main()
