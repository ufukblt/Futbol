import hashlib, json, tempfile, unittest
from pathlib import Path

from pitchapi_coverage_report import build_coverage_report


class PitchAPICoverageReportTests(unittest.TestCase):
    def test_complete_shot_xg_lineup_stats_and_events_are_counted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            payloads={
                "shots":{"data":{"periods":[{"period":"FirstHalf","shots":[
                    {"id":"s1","team_id":"home","expected_goals":0.2,"situation":"RegularPlay"},
                    {"id":"s2","team_id":"away","expected_goals":0.1,"situation":"Penalty"}
                ]}]}},
                "lineups":{"data":{"home":{"confirmed":True},"away":{"confirmed":True}}},
                "stats":{"data":{"stats":[{"name":"Expected goals","home":0.2,"away":0.1}]}},
                "events":{"data":{"events":[{"type":"Goal"}]}}
            }
            records=[]
            for endpoint,payload in payloads.items():
                path=root/f"{endpoint}.json"
                path.write_text(json.dumps(payload),encoding="utf-8")
                records.append({"source_key":f"matches/m_123/{endpoint}","path":str(path),"http_status":200,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
            manifest={
                "matches_seen":1,"match_index":[{
                    "match_id":"m_123","league":"Premier League",
                    "kickoff_utc":"2026-12-12T15:00:00Z","completed":True,
                    "home_team_id":"home","away_team_id":"away"
                }],
                "records":records,"errors":[],"data_shape_errors":[]
            }
            mp=root/"manifest.json";mp.write_text(json.dumps(manifest),encoding="utf-8")
            report=build_coverage_report(mp,"2026-12-13T10:00:00Z")
            league=report["by_league"]["Premier League"]
            self.assertEqual(league["matches_with_complete_xg"],1)
            self.assertEqual(league["shots_total"],2)
            self.assertEqual(league["shots_with_xg"],2)
            self.assertEqual(league["confirmed_lineup_matches"],1)
            self.assertEqual(league["stats_matches"],1)
            self.assertEqual(league["event_matches"],1)
            self.assertEqual(league["teams_with_five_complete_xg_matches"],0)
            self.assertFalse(report["raw_payloads_committed"])
            self.assertEqual(report["use_status"],"RESEARCH_ONLY_NOT_A_LICENSED_BETTING_INTEGRATION_FEED")

    def test_missing_shot_xg_is_not_treated_as_zero(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shots={"data":{"shots":[
                {"id":"s1","team_id":"home","expected_goals":0.2},
                {"id":"s2","team_id":"away"}
            ]}}
            path=root/"shots.json";path.write_text(json.dumps(shots),encoding="utf-8")
            manifest={"matches_seen":1,"match_index":[{
                "match_id":"m_456","league":"La Liga","kickoff_utc":"2026-12-12T15:00:00Z",
                "completed":True,"home_team_id":"home","away_team_id":"away"
            }],"records":[{"source_key":"matches/m_456/shots","path":str(path),"http_status":200,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}],
                "errors":[],"data_shape_errors":[]}
            mp=root/"manifest.json";mp.write_text(json.dumps(manifest),encoding="utf-8")
            report=build_coverage_report(mp,"2026-12-13T10:00:00Z")
            league=report["by_league"]["La Liga"]
            self.assertEqual(league["matches_with_complete_xg"],0)
            self.assertEqual(league["shots_missing_xg"],1)
            self.assertEqual(league["shot_xg_field_coverage"],0.5)



    def test_corrupt_payload_hash_is_not_used_for_xg_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            path=root/"shots.json"
            path.write_text(json.dumps({"data":{"shots":[
                {"team_id":"home","expected_goals":0.2},
                {"team_id":"away","expected_goals":0.1}
            ]}}),encoding="utf-8")
            manifest={"matches_seen":1,"match_index":[{
                "match_id":"m_789","league":"Serie A","kickoff_utc":"2026-12-12T15:00:00Z",
                "completed":True,"home_team_id":"home","away_team_id":"away"
            }],"records":[{"source_key":"matches/m_789/shots","path":str(path),
                            "http_status":200,"sha256":"0"*64}],
                "errors":[],"data_shape_errors":[]}
            mp=root/"manifest.json";mp.write_text(json.dumps(manifest),encoding="utf-8")
            report=build_coverage_report(mp,"2026-12-13T10:00:00Z")
            league=report["by_league"]["Serie A"]
            self.assertEqual(league["shots_endpoint_matches"],0)
            self.assertEqual(league["matches_with_complete_xg"],0)

if __name__=="__main__":
    unittest.main()
