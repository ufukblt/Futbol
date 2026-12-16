import json
import tempfile
import unittest
from pathlib import Path

from strikerapi_prior_season_xg_probe import collect, team_stats_summary, COSTS


class StrikerApiPriorSeasonXgProbeTests(unittest.TestCase):
    def make_caller(self, start_balance=87, missing_header=False):
        balance={"value":start_balance}
        calls=[]
        def caller(endpoint,params,api_key):
            calls.append((endpoint,params))
            balance["value"]-=COSTS[endpoint]
            if endpoint=="get_data_status":
                payload={"data":{"datasets":[]}}
            else:
                payload={"data":{"season":2025,"teams":[
                    {"team_id":f"{params['league']}-{i}","display_name":f"Team {i}",
                     "games":5,"xg_for":1.4,"xg_against":1.1}
                    for i in range(20)
                ],"count":20,"method":"per-match averages"}}
            headers={} if missing_header else {"X-Credits-Remaining":str(balance["value"])}
            return payload,200,headers
        return caller,calls,balance

    def test_collects_five_league_prior_aggregates_with_credit_reserve(self):
        caller,calls,balance=self.make_caller()
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("api-key",Path(tmp),max_credits=26,reserve_credits=50,
                            season=2025,last=5,caller=caller)
            self.assertEqual(summary["snapshot_count"],6)
            self.assertEqual(summary["estimated_credits_used"],26)
            self.assertEqual(summary["provider_credits_remaining"],61)
            self.assertGreaterEqual(balance["value"],50)
            self.assertEqual(summary["league_stats"]["Bundesliga"]["teams_with_both_xg_fields"],20)
            ingest=json.loads((Path(tmp)/"ingest_payload.json").read_text())
            self.assertEqual(len(ingest["snapshots"]),6)
            self.assertTrue(all(len(x["payload_sha256"])==64 for x in ingest["snapshots"]))
            stats_calls=[x for x in calls if x[0]=="get_team_stats"]
            self.assertEqual(len(stats_calls),5)
            self.assertTrue(all(x[1]["season"]==2025 and x[1]["last"]==5 for x in stats_calls))

    def test_missing_credit_header_stops_before_team_stats(self):
        caller,calls,_=self.make_caller(missing_header=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("api-key",Path(tmp),caller=caller)
            self.assertEqual(len(calls),1)
            self.assertEqual(summary["snapshot_count"],1)
            self.assertEqual(summary["stop_reason"],"CREDIT_HEADER_MISSING_STOPPED")

    def test_low_balance_preserves_reserve_and_stops_before_five_leagues(self):
        caller,calls,balance=self.make_caller(start_balance=70)
        with tempfile.TemporaryDirectory() as tmp:
            summary=collect("api-key",Path(tmp),max_credits=26,reserve_credits=50,caller=caller)
            self.assertLessEqual(summary["estimated_credits_used"],20)
            self.assertGreaterEqual(balance["value"],50)
            self.assertEqual(summary["stop_reason"],"PER_RUN_CREDIT_CAP")

    def test_null_xg_is_unknown_not_zero(self):
        payload={"data":{"teams":[
            {"team_id":"1","games":5,"xg_for":None,"xg_against":1.2},
            {"team_id":"2","games":5,"xg_for":1.5,"xg_against":None},
        ]}}
        result=team_stats_summary(payload)
        self.assertEqual(result["teams_with_xg_for"],1)
        self.assertEqual(result["teams_with_xg_against"],1)
        self.assertEqual(result["teams_with_both_xg_fields"],0)


if __name__=="__main__":
    unittest.main()
