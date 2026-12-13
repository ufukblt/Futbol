import unittest
from team_match_history import (
    build_normalized_result_rows,
    assess_league_result_freshness,
)


class NormalizedResultHistoryTests(unittest.TestCase):
    def setUp(self):
        self.sha="a"*64
        self.cutoff="2026-12-13T10:00:00Z"
        self.fixtures=[{
            "match_key":"m1","league":"Premier League",
            "kickoff_utc":"2026-12-12T15:00:00Z",
            "home_team":"Arsenal","away_team":"Chelsea",
            "match_status":"COMPLETED","is_completed":"true"
        }]
        self.observations=[]
        for field,value in (("home_goals","2"),("away_goals","1")):
            self.observations.append({
                "match_key":"m1","source":"open-matchday","field":field,
                "value":value,"observed_at_utc":"2026-12-12T18:00:00Z",
                "evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":self.sha
            })
        self.aliases={"aliases":{"Premier League":{"Open-Matchday":{
            "Arsenal":"arsenal","Chelsea":"chelsea"
        }}}}

    def test_builds_only_complete_pre_cutoff_result_rows_with_explicit_aliases(self):
        rows,unresolved=build_normalized_result_rows(
            self.fixtures,self.observations,self.aliases,self.cutoff)
        self.assertEqual(len(rows),1)
        self.assertEqual(unresolved,[])
        self.assertEqual(rows[0]["home_key"],"arsenal")
        self.assertEqual(rows[0]["away_key"],"chelsea")
        self.assertEqual(rows[0]["hg"],2)
        self.assertEqual(rows[0]["ag"],1)
        self.assertIsNone(rows[0]["hxg"])
        self.assertEqual(rows[0]["license_status"],"RESTRICTED")

    def test_incomplete_score_pair_is_not_imputed(self):
        rows,unresolved=build_normalized_result_rows(
            self.fixtures,self.observations[:1],self.aliases,self.cutoff)
        self.assertEqual(rows,[])

    def test_late_capture_and_future_kickoff_are_excluded(self):
        late=[dict(x,observed_at_utc="2026-12-13T11:00:00Z") for x in self.observations]
        rows,_=build_normalized_result_rows(self.fixtures,late,self.aliases,self.cutoff)
        self.assertEqual(rows,[])
        future_fixture=[dict(self.fixtures[0],kickoff_utc="2026-12-13T11:00:00Z")]
        rows,_=build_normalized_result_rows(future_fixture,self.observations,self.aliases,self.cutoff)
        self.assertEqual(rows,[])

    def test_unresolved_team_alias_is_not_fuzzy_matched(self):
        aliases={"aliases":{"Premier League":{"Open-Matchday":{"Arsenal":"arsenal"}}}}
        rows,unresolved=build_normalized_result_rows(
            self.fixtures,self.observations,aliases,self.cutoff)
        self.assertEqual(rows,[])
        self.assertEqual(len(unresolved),1)
        self.assertFalse(unresolved[0]["away_resolved"])

    def test_overdue_unresolved_fixture_blocks_league(self):
        fixtures=list(self.fixtures)+[{
            "match_key":"pending","league":"Premier League",
            "kickoff_utc":"2026-12-12T17:00:00Z",
            "home_team":"Liverpool","away_team":"Leeds",
            "match_status":"SCHEDULED_OR_UNKNOWN","is_completed":"false"
        }]
        rows,_=build_normalized_result_rows(
            self.fixtures,self.observations,self.aliases,self.cutoff)
        status=assess_league_result_freshness(fixtures,rows,self.cutoff)
        self.assertEqual(status["Premier League"]["status"],"INELIGIBLE")
        self.assertIn("OVERDUE_UNRESOLVED_FIXTURES",status["Premier League"]["reasons"])
        self.assertEqual(status["Premier League"]["overdue_unresolved_fixture_count"],1)

    def test_recent_complete_feed_passes(self):
        rows,_=build_normalized_result_rows(
            self.fixtures,self.observations,self.aliases,self.cutoff)
        status=assess_league_result_freshness(self.fixtures,rows,self.cutoff)
        self.assertEqual(status["Premier League"]["status"],"FRESH")
        self.assertTrue(status["Premier League"]["eligible"])

    def test_latest_result_older_than_72_hours_blocks_league(self):
        fixtures=[dict(self.fixtures[0],kickoff_utc="2026-12-08T15:00:00Z")]
        obs=[dict(x,observed_at_utc="2026-12-08T18:00:00Z") for x in self.observations]
        rows,_=build_normalized_result_rows(fixtures,obs,self.aliases,self.cutoff)
        status=assess_league_result_freshness(fixtures,rows,self.cutoff)
        self.assertEqual(status["Premier League"]["status"],"INELIGIBLE")
        self.assertIn("LATEST_RESULT_STALE",status["Premier League"]["reasons"])



    def test_completed_fixture_without_verified_score_blocks_league(self):
        fixtures=list(self.fixtures)+[{
            "match_key":"completed_missing_score","league":"Premier League",
            "kickoff_utc":"2026-12-12T19:00:00Z",
            "home_team":"Liverpool","away_team":"Leeds",
            "match_status":"COMPLETED","is_completed":"true"
        }]
        rows,_=build_normalized_result_rows(
            self.fixtures,self.observations,self.aliases,self.cutoff)
        status=assess_league_result_freshness(fixtures,rows,self.cutoff)
        self.assertEqual(status["Premier League"]["status"],"INELIGIBLE")
        self.assertEqual(status["Premier League"]["overdue_unresolved_fixture_count"],1)
        self.assertEqual(status["Premier League"]["overdue_unresolved_fixtures"][0]["reason"],
                         "COMPLETED_WITHOUT_VERIFIED_SCORE")


    def test_timezone_naive_overdue_fixture_blocks_league(self):
        fixtures=list(self.fixtures)+[{
            "match_key":"naive","league":"Premier League",
            "kickoff_utc":"2026-12-12T19:00:00",
            "home_team":"Liverpool","away_team":"Leeds",
            "match_status":"SCHEDULED_OR_UNKNOWN","is_completed":"false"
        }]
        rows,_=build_normalized_result_rows(
            self.fixtures,self.observations,self.aliases,self.cutoff)
        status=assess_league_result_freshness(fixtures,rows,self.cutoff)
        self.assertEqual(status["Premier League"]["status"],"INELIGIBLE")
        self.assertEqual(status["Premier League"]["overdue_unresolved_fixtures"][0]["reason"],
                         "INVALID_OR_TIMEZONE_NAIVE_KICKOFF")

if __name__=="__main__":
    unittest.main()
