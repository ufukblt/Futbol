import unittest

from strikerapi_shotmap_scope_estimate import probe, probe_all, summarize, LEAGUE_SLUGS


class StrikerApiShotmapScopeEstimateTests(unittest.TestCase):
    def test_estimate_uses_by_match_without_team_or_shot_rows(self):
        calls=[]
        def caller(endpoint,params,key):
            calls.append((endpoint,params))
            return {"data":{"estimated_credits":10}},200,{"X-Credits-Remaining":"27"}
        result=probe("key","Bundesliga",2026,caller)
        self.assertEqual(calls[0][0],"get_shot_map")
        self.assertTrue(calls[0][1]["by_match"])
        self.assertTrue(calls[0][1]["estimate_only"])
        self.assertNotIn("team",calls[0][1])
        self.assertNotIn("include_shots",calls[0][1])
        self.assertEqual(result["estimated_credits"],10)
        self.assertTrue(result["estimate_only_response"])
        self.assertTrue(result["coverage_only"])
        self.assertEqual(result["credits_remaining_header"],"27")
        self.assertFalse(result["raw_payload_logged"])

    def test_all_league_estimates_are_separate_and_cost_free(self):
        calls=[]
        def caller(endpoint,params,key):
            calls.append((endpoint,params))
            return {"data":{"estimated_credits":10}},200,{}
        result=probe_all("key",2026,caller)
        self.assertEqual(len(calls),5)
        self.assertEqual({p["league"] for _,p in calls},set(LEAGUE_SLUGS.values()))
        self.assertTrue(all(p["by_match"] and p["estimate_only"] for _,p in calls))
        self.assertTrue(all("team" not in p for _,p in calls))
        self.assertEqual(result["credits_spent"],0)
        self.assertEqual(len(result["leagues"]),5)

    def test_summary_counts_by_match_coverage_but_never_claims_xg(self):
        payload={"data":{"by_match":[
            {"game_id":"g1","date":"2026-05-01","team_id":"t1","shot_coverage":"full"},
            {"game_id":"g1","date":"2026-05-01","team_id":"t2","shot_coverage":"full"},
            {"game_id":"g2","date":"2026-05-02","team_id":"t1","shot_coverage":"partial"},
        ]}}
        result=summarize(payload)
        self.assertEqual(result["by_match_rows"],3)
        self.assertEqual(result["distinct_games"],2)
        self.assertEqual(result["distinct_teams"],2)
        self.assertEqual(result["pit_xg_values"],0)
        self.assertTrue(result["coverage_only"])
        self.assertNotIn("by_match",result)

    def test_summary_counts_pit_shots_for_single_match_response(self):
        payload={"data":{"model_version":"pit-scale-v2","shot_coverage":"full","shots":[
            {"game_id":"g1","date":"2026-05-01","team_id":"t1","xg_point_in_time":0.2},
            {"game_id":"g1","date":"2026-05-01","team_id":"t2","xg_point_in_time":0.1},
            {"game_id":"g2","date":"2026-05-02","team_id":"t1","xg_point_in_time":None},
        ]}}
        result=summarize(payload)
        self.assertEqual(result["shots_returned"],3)
        self.assertEqual(result["distinct_games"],2)
        self.assertEqual(result["distinct_teams"],2)
        self.assertEqual(result["pit_xg_values"],2)
        self.assertFalse(result["coverage_only"])
        self.assertNotIn("shots",result)


if __name__=="__main__":
    unittest.main()
