import csv, json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path

from audit_result_completeness import audit_result_completeness


class ResultCompletenessAuditTests(unittest.TestCase):
    def test_report_blocks_league_with_overdue_unresolved_match(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            fixtures=[
                {"match_key":"m1","league":"Premier League","kickoff_utc":"2026-12-12T15:00:00Z",
                 "home_team":"Arsenal","away_team":"Chelsea","match_status":"COMPLETED","is_completed":"true",
                 "primary_source":"open-matchday","primary_snapshot_sha256":"b"*64,
                 "primary_retrieved_at_utc":"2026-12-13T10:00:00Z"},
                {"match_key":"m2","league":"Premier League","kickoff_utc":"2026-12-12T17:30:00Z",
                 "home_team":"Liverpool","away_team":"Leeds","match_status":"SCHEDULED_OR_UNKNOWN","is_completed":"false",
                 "primary_source":"open-matchday","primary_snapshot_sha256":"b"*64,
                 "primary_retrieved_at_utc":"2026-12-13T10:00:00Z"},
            ]
            observations=[
                {"match_key":"m1","source":"open-matchday","field":"home_goals","value":"2",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":"a"*64},
                {"match_key":"m1","source":"open-matchday","field":"away_goals","value":"1",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":"a"*64},
            ]
            aliases={"aliases":{"Premier League":{"Open-Matchday":{
                "Arsenal":"arsenal","Chelsea":"chelsea"
            }}}}
            fp=root/"fixtures.csv";op=root/"observations.csv";ap=root/"aliases.json";mp=root/"manifest.json"
            with fp.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=fixtures[0].keys());w.writeheader();w.writerows(fixtures)
            with op.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=observations[0].keys());w.writeheader();w.writerows(observations)
            ap.write_text(json.dumps(aliases),encoding="utf-8")
            mp.write_text(json.dumps({"upstream_build_summary":{"generated_at_utc":"2026-12-13T09:00:00Z","freshness_status":"FRESH","sha256":"c"*64},"records":[{"dataset":"fixtures","upstream_build_summary_sha256":"c"*64},{"dataset":"results","league":"Premier League","upstream_latest_result_date":"2026-12-12","upstream_build_summary_sha256":"c"*64}]}),encoding="utf-8")
            report=audit_result_completeness(fp,op,ap,"2026-12-13T20:00:00Z",open_manifest_path=mp)
            self.assertEqual(report["overall_status"],"BLOCKED")
            league=report["by_league"]["Premier League"]
            self.assertEqual(league["overdue_unresolved_fixture_count"],1)
            self.assertIn("OVERDUE_UNRESOLVED_FIXTURES",league["reasons"])

    def test_fresh_result_feed_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            fixtures=[{"match_key":"m1","league":"Premier League","kickoff_utc":"2026-12-12T15:00:00Z",
                       "home_team":"Arsenal","away_team":"Chelsea","match_status":"COMPLETED","is_completed":"true"}]
            observations=[
                {"match_key":"m1","source":"open-matchday","field":"home_goals","value":"2",
                 "observed_at_utc":"2026-12-12T18:00:00Z","evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":"a"*64},
                {"match_key":"m1","source":"open-matchday","field":"away_goals","value":"1",
                 "observed_at_utc":"2026-12-12T18:00:00Z","evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":"a"*64},
            ]
            aliases={"aliases":{"Premier League":{"Open-Matchday":{"Arsenal":"arsenal","Chelsea":"chelsea"}}}}
            fp=root/"fixtures.csv";op=root/"observations.csv";ap=root/"aliases.json";mp=root/"manifest.json"
            with fp.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=fixtures[0].keys());w.writeheader();w.writerows(fixtures)
            with op.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=observations[0].keys());w.writeheader();w.writerows(observations)
            ap.write_text(json.dumps(aliases),encoding="utf-8")
            mp.write_text(json.dumps({"upstream_build_summary":{"generated_at_utc":"2026-12-13T09:00:00Z","freshness_status":"FRESH","sha256":"c"*64},"records":[{"dataset":"fixtures","upstream_build_summary_sha256":"c"*64},{"dataset":"results","league":"Premier League","upstream_latest_result_date":"2026-12-12","upstream_build_summary_sha256":"c"*64}]}),encoding="utf-8")
            report=audit_result_completeness(fp,op,ap,"2026-12-13T10:00:00Z",open_manifest_path=mp)
            self.assertEqual(report["overall_status"],"FRESH")
            self.assertTrue(report["by_league"]["Premier League"]["eligible"])


if __name__=="__main__":
    unittest.main()
