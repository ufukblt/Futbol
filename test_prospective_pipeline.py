import json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from create_prospective_locks import create_locks, team_history_readiness
from audit_completed_forecasts import audit_completed
from forecast_locker import lock_forecast

class ProspectivePipelineTests(unittest.TestCase):
    def test_create_lock_requires_two_fresh_sources_and_records_missing_fields(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            kickoff=now+timedelta(days=1)
            rec={"created_at_utc":now.isoformat(),"open_matchday_retrieved_at_utc":now.isoformat(),
                "espn_retrieved_at_utc":now.isoformat(),"records":[{"status":"MATCHED","espn_event_id":"e1","league":"Premier League",
                "open_home":"A","open_away":"B"}]}
            espn={"created_at_utc":now.isoformat(),"events":[{"event_id":"e1","league_slug":"eng.1",
                "kickoff_utc":kickoff.isoformat(),"status_state":"pre","completed":False}]}
            op={"created_at_utc":now.isoformat()}
            for name,obj in [("rec.json",rec),("espn.json",espn),("open.json",op)]:
                (root/name).write_text(json.dumps(obj))
            prediction={"lambda_home":1.2,"lambda_away":0.8,"score":"1-0"}
            history=[]
            for i in range(10):
                day=now.date()-timedelta(days=10-i)
                history.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c",
                    "date":day,"hg":1,"ag":0,"hxg":1.1,"axg":0.7})
                history.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b",
                    "date":day,"hg":0,"ag":1,"hxg":0.7,"axg":1.1})
            with patch("create_prospective_locks.load_matches",return_value=history), \
                 patch("create_prospective_locks.predict",return_value=prediction):
                result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",
                                    now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],1)
            locked=json.loads((root/"locks"/"eng-1-e1.json").read_text())
            self.assertEqual(locked["data_quality"]["confirmed_lineups"],"NOT_AVAILABLE")
            self.assertIn("harman50",locked["predictions"])
            self.assertEqual(locked["model_version"],"repository-core-v1-research-only")
            self.assertEqual(locked["data_quality"]["model_parity_to_v26_workbook"],"NOT_VERIFIED")
            self.assertEqual(locked["data_quality"]["production_release_status"],"HOLD_RESEARCH_ONLY")
            self.assertEqual(len(locked["model_code_sha256"]),64)
            self.assertEqual(len(locked["lock_pipeline_code_sha256"]),64)

    def test_missing_workbook_does_not_create_locks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            result=create_locks(p/"missing.xlsx",p/"r.json",p/"e.json",p/"o.json",
                                now=datetime(2026,12,9,tzinfo=timezone.utc),lock_root=p/"locks")
            self.assertEqual(result["reason"],"CANONICAL_WORKBOOK_NOT_PRESENT")

    def test_completed_event_writes_separate_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            kickoff=now-timedelta(hours=2)
            lock_root=p/"locks"; audit_root=p/"audits"
            payload={"forecast_id":"eng-1-e1","created_at_utc":(kickoff-timedelta(hours=2)).isoformat(),
                "kickoff_utc":kickoff.isoformat(),"input_cutoff_utc":(kickoff-timedelta(hours=2)).isoformat(),
                "league":"Premier League","home":"A","away":"B","model_version":"v1",
                "source_event_id":"e1","source_snapshot_ids":["snap"],"data_quality":{},"predictions":{"form":{"score":"1-0"},"xg":None,"harman50":None}}
            lock_forecast(payload,now=kickoff-timedelta(hours=1),root=lock_root)
            espn=p/"espn.json"
            espn.write_text(json.dumps({"created_at_utc":now.isoformat(),"events":[{"event_id":"e1","completed":True,
                "teams":[{"home_away":"home","score":"2"},{"home_away":"away","score":"1"}]}]}))
            result=audit_completed(espn,lock_root,audit_root,now=now)
            self.assertEqual(result["created"],1)
            self.assertTrue((audit_root/"eng-1-e1.json").exists())
            locked=json.loads((lock_root/"eng-1-e1.json").read_text())
            self.assertEqual(locked["predictions"]["form"]["score"],"1-0")


    def test_partial_model_lock_preserves_unavailable_tracks_as_null(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            kickoff=now+timedelta(days=1)
            rec={"created_at_utc":now.isoformat(),"open_matchday_retrieved_at_utc":now.isoformat(),
                "espn_retrieved_at_utc":now.isoformat(),"records":[{"status":"MATCHED","espn_event_id":"e2","league":"Premier League","open_home":"A","open_away":"B"}]}
            espn={"created_at_utc":now.isoformat(),"events":[{"event_id":"e2","league_slug":"eng.1","kickoff_utc":kickoff.isoformat(),"status_state":"pre","completed":False}]}
            op={"created_at_utc":now.isoformat()}
            for name,obj in [("rec.json",rec),("espn.json",espn),("open.json",op)]:
                (root/name).write_text(json.dumps(obj))
            history=[]
            for i in range(10):
                day=now.date()-timedelta(days=10-i)
                history.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c","date":day,"hg":1,"ag":0,"hxg":None,"axg":None})
                history.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b","date":day,"hg":0,"ag":1,"hxg":None,"axg":None})
            with patch("create_prospective_locks.load_matches",return_value=history), patch("create_prospective_locks.predict",side_effect=[{"score":"1-0"},None]):
                result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],1)
            locked=json.loads((root/"locks"/"eng-1-e2.json").read_text())
            self.assertEqual(locked["predictions"]["form"]["score"],"1-0")
            self.assertIsNone(locked["predictions"]["xg"])
            self.assertIsNone(locked["predictions"]["harman50"])

    def test_history_readiness_requires_ten_prior_matches_and_freshness(self):
        now=datetime(2026,12,9,16,tzinfo=timezone.utc)
        rows=[]
        for i in range(10):
            day=now.date()-timedelta(days=10-i)
            rows.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c",
                "date":day,"hg":1,"ag":0,"hxg":1.1,"axg":0.7})
            rows.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b",
                "date":day,"hg":0,"ag":1,"hxg":0.7,"axg":1.1})
        ready=team_history_readiness(rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["home_prior_matches"],10)
        self.assertTrue(ready["xg_window_complete"])
        nine=team_history_readiness(rows[2:],"Premier League","a","b",now+timedelta(days=1))
        self.assertFalse(nine["ready"])
        stale_rows=[]
        for i in range(10):
            day=now.date()-timedelta(days=30-i)
            stale_rows.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c",
                "date":day,"hg":1,"ag":0,"hxg":1.1,"axg":0.7})
            stale_rows.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b",
                "date":day,"hg":0,"ag":1,"hxg":0.7,"axg":1.1})
        stale=team_history_readiness(stale_rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertFalse(stale["ready"])
        self.assertFalse(stale["fresh_history"])

    def test_history_readiness_excludes_same_day_and_other_league(self):
        now=datetime(2026,12,9,16,tzinfo=timezone.utc)
        rows=[{"league":"Premier League","home":"A","away":"B","home_key":"a","away_key":"b",
            "date":now.date(),"hg":1,"ag":0,"hxg":1.1,"axg":0.7}]
        result=team_history_readiness(rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertEqual(result["home_prior_matches"],1)
        other=team_history_readiness(rows,"La Liga","a","b",now+timedelta(days=1))
        self.assertEqual(other["home_prior_matches"],0)

    def test_source_snapshot_mismatch_prevents_lock(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            kickoff=now+timedelta(days=1)
            rec={"created_at_utc":now.isoformat(),"open_matchday_retrieved_at_utc":(now-timedelta(minutes=1)).isoformat(),
                "espn_retrieved_at_utc":now.isoformat(),"records":[]}
            espn={"created_at_utc":now.isoformat(),"events":[]}
            op={"created_at_utc":now.isoformat()}
            for name,obj in [("rec.json",rec),("espn.json",espn),("open.json",op)]:
                (root/name).write_text(json.dumps(obj))
            result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",
                now=now,lock_root=root/"locks")
            self.assertEqual(result["reason"],"RECONCILIATION_SOURCE_SNAPSHOT_MISMATCH")
            self.assertEqual(result["created"],0)

if __name__=="__main__":
    unittest.main()
