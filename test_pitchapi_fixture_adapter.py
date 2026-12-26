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
          ("RC Deportivo","Deportivo A Coruña"),
          ("1. FC Union Berlin","Union Berlin"),
          ("Internazionale","Inter"),
          ("Olympique de Marseille","Marseille")
        ]
        for left,right in pairs:
            self.assertEqual(adapter.team_key(left),adapter.team_key(right))

    def test_ligue1_names_map_to_exact_historical_provider_names(self):
        cases = {
            "Stade Brestois 29": "Brest",
            "ESTAC Troyes": "Troyes",
            "AJ Auxerre": "Auxerre",
            "Toulouse FC": "Toulouse",
            "Angers SCO": "Angers",
            "Le Mans FC": "Le Mans",
            "RC Strasbourg Alsace": "Strasbourg",
            "RC Lens": "Lens",
            "Havre Athletic Club": "Le Havre",
            "OGC Nice": "Nice",
            "AS Monaco": "Monaco",
            "Paris Saint-Germain": "Paris Saint-Germain",
        }
        for source_name, provider_name in cases.items():
            with self.subTest(source_name=source_name):
                self.assertEqual(adapter.team_key(source_name), adapter.team_key(provider_name))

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

    def test_unverified_0100_placeholder_uses_espn_time_without_fake_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            payload={"schema":"pitchapi-match-team-xg-v1","matches":[
                {"league":"Premier League","home_team_id":"t1","home_team":"Manchester United","away_team_id":"t2","away_team":"AFC Bournemouth"}
            ]}
            mp=root/"matches.json"; mp.write_text(json.dumps(payload),encoding="utf-8")
            rec={"created_at_utc":"2026-12-13T12:00:00Z","records":[
                {"league":"Premier League","open_home":"Man Utd","open_away":"Bournemouth","status":"MATCHED",
                 "open_time":"01:00","kickoff_time_status":"UNVERIFIED_PLACEHOLDER",
                 "espn_event_id":"401999002","espn_kickoff_utc":"2099-12-13T15:00:00Z",
                 "kickoff_delta_minutes":None}
            ]}
            rp=root/"reconciliation.json"; rp.write_text(json.dumps(rec),encoding="utf-8")
            out=root/"out"
            result=adapter.adapt(mp,rp,out,now=adapter.parse_utc("2026-12-13T12:30:00Z"))
            self.assertEqual(result["cross_source_reconciled_fixtures"],1)
            csv_text=(out/"upcoming_reconciled_fixtures.csv").read_text(encoding="utf-8")
            self.assertIn("ESPN_TIME_SOURCE_OPEN_MATCHDAY_PLACEHOLDER",csv_text)

    def test_unverified_0000_placeholder_uses_espn_time_without_fake_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            payload={"schema":"pitchapi-match-team-xg-v1","matches":[
                {"league":"Ligue 1","home_team_id":"t1","home_team":"Auxerre","away_team_id":"t2","away_team":"Monaco"}
            ]}
            mp=root/"matches.json"; mp.write_text(json.dumps(payload),encoding="utf-8")
            rec={"created_at_utc":"2026-12-13T12:00:00Z","records":[
                {"league":"Ligue 1","open_home":"AJ Auxerre","open_away":"AS Monaco","status":"MATCHED",
                 "open_time":"00:00","kickoff_time_status":"UNVERIFIED_PLACEHOLDER",
                 "espn_event_id":"401999003","espn_kickoff_utc":"2099-12-13T15:00:00Z",
                 "kickoff_delta_minutes":None}
            ]}
            rp=root/"reconciliation.json"; rp.write_text(json.dumps(rec),encoding="utf-8")
            out=root/"out"
            result=adapter.adapt(mp,rp,out,now=adapter.parse_utc("2026-12-13T12:30:00Z"))
            self.assertEqual(result["cross_source_reconciled_fixtures"],1)
            csv_text=(out/"upcoming_reconciled_fixtures.csv").read_text(encoding="utf-8")
            self.assertIn("ESPN_TIME_SOURCE_OPEN_MATCHDAY_PLACEHOLDER",csv_text)

    def test_live_reconciliation_names_resolve_to_exact_pitchapi_names(self):
        cases = {
            "Brighton": "Brighton & Hove Albion", "Coventry": "Coventry City",
            "Ipswich": "Ipswich Town", "Atlético de Madrid": "Atlético Madrid",
            "CA Osasuna": "Osasuna", "Elche CF": "Elche", "FC Barcelona": "Barcelona",
            "Getafe CF": "Getafe", "Levante UD": "Levante", "Málaga CF": "Málaga",
            "R. Racing Club": "Racing Santander", "RC Deportivo": "Deportivo A Coruña",
            "RCD Espanyol de Barcelona": "Espanyol", "Sevilla FC": "Sevilla",
            "Valencia CF": "Valencia", "Villarreal CF": "Villarreal",
            "1. FC Union Berlin": "Union Berlin", "1. FSV Mainz 05": "Mainz 05",
            "Bayer 04 Leverkusen": "Bayer Leverkusen", "FC Augsburg": "Augsburg",
            "FC Schalke 04": "Schalke 04", "SC Freiburg": "Freiburg",
            "SC Paderborn 07": "Paderborn", "SV 07 Elversberg": "Elversberg",
            "SV Werder Bremen": "Werder Bremen", "TSG Hoffenheim": "Hoffenheim",
            "Internazionale": "Inter", "AS Monaco": "Monaco", "FC Lorient": "Lorient",
            "LOSC Lille": "Lille", "Olympique Lyonnais": "Lyon",
            "Olympique de Marseille": "Marseille", "Stade Rennais FC": "Rennes",
        }
        for source_name, provider_name in cases.items():
            with self.subTest(source_name=source_name):
                self.assertEqual(adapter.team_key(source_name), adapter.team_key(provider_name))

if __name__=="__main__": unittest.main()
