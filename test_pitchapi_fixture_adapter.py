import json, tempfile, unittest
from pathlib import Path
import pitchapi_fixture_adapter as adapter

class PitchApiFixtureAdapterTests(unittest.TestCase):
    def test_five_league_alias_crosswalk_is_exact(self):
        pairs=[
          ("Brighton","Brighton & Hove Albion"),
          ("FC Barcelona","Barcelona"),
          ("Atlético de Madrid","Atlético Madrid"),
          ("Bayer 04 Leverkusen","Bayer Leverkusen"),
          ("Internazionale","Inter"),
          ("Olympique de Marseille","Marseille"),
          ("RC Deportivo","Deportivo A Coruña")
        ]
        for left,right in pairs:
            self.assertEqual(adapter.team_key(left),adapter.team_key(right))

    def test_exact_reconciliation_aliases_to_provider_team_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            payload={"schema":"pitchapi-match-team-xg-v1","matches":[
                {"league":"Premier League","home_team_id":"t1","home_team":"Manchester United","away_team_id":"t2","away_team":"AFC Bournemouth"}
            ]}
            mp=root/"matches.json"; mp.write_text(json.dumps(payload),encoding="utf-8")
            rec={"created_at_utc":"2026-12-13T12:00:00Z","records":[
                {"league":"Premier League","open_home":"Man Utd","open_away":"Bournemouth","status":"MATCHED",
                 "espn_event_id":"401999001","espn_kickoff_utc":"2099-12-13T15:00:00Z","kickoff_delta_minutes":0}
            ]}
            rp=root/"reconciliation.json"; rp.write_text(json.dumps(rec),encoding="utf-8")
            out=root/"out"
            result=adapter.adapt(mp,rp,out,now=adapter.parse_utc("2026-12-13T12:30:00Z"))
            self.assertEqual(result["cross_source_reconciled_fixtures"],1)
            csv_text=(out/"upcoming_reconciled_fixtures.csv").read_text(encoding="utf-8")
            self.assertIn("Manchester United",csv_text)
            self.assertIn("AFC Bournemouth",csv_text)

if __name__=="__main__": unittest.main()
