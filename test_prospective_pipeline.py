import json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from create_prospective_locks import create_locks
from audit_completed_forecasts import audit_completed
from forecast_locker import lock_forecast

class ProspectivePipelineTests(unittest.TestCase):
    def test_create_lock_requires_two_fresh_sources_and_records_missing_fields(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            kickoff=now+timedelta(days=1)
            rec={"created_at_utc":now.isoformat(),"records":[{"status":"MATCHED","espn_event_id":"e1","league":"Premier League",
                "open_home":"A","open_away":"B"}],"open_matchday_retrieved_at_utc":now.isoformat(),"espn_retrieved_at_utc":now.isoformat()}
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
                 patch("create_prospective_locks.load_supplemental_results",return_value={"status":"SKIPPED","records":[],"counts":{}}), \
                 patch("create_prospective_locks.predict",return_value=prediction):
                result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",
                                    now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],1)
            locked=json.loads((root/"locks"/"eng-1-e1.json").read_text())
            self.assertEqual(locked["data_quality"]["confirmed_lineups"],"NOT_AVAILABLE")
            self.assertEqual(locked["data_quality"]["home_prior_matches"],10)
            self.assertEqual(locked["data_quality"]["away_prior_matches"],10)
            self.assertIn("harman50",locked["predictions"])

    def test_stale_team_history_is_not_locked(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc); kickoff=now+timedelta(days=1)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            docs={"rec.json":{"created_at_utc":now.isoformat(),"open_matchday_retrieved_at_utc":now.isoformat(),"espn_retrieved_at_utc":now.isoformat(),
                "records":[{"status":"MATCHED","espn_event_id":"e-old","league":"Premier League","open_home":"A","open_away":"B"}]},
              "espn.json":{"created_at_utc":now.isoformat(),"events":[{"event_id":"e-old","league_slug":"eng.1","kickoff_utc":kickoff.isoformat(),"status_state":"pre","completed":False}]},
              "open.json":{"created_at_utc":now.isoformat()}}
            for name,obj in docs.items():(root/name).write_text(json.dumps(obj))
            history=[]
            for i in range(10):
                day=now.date()-timedelta(days=30-i)
                history.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c","date":day,"hg":1,"ag":0,"hxg":1.1,"axg":.7})
                history.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b","date":day,"hg":0,"ag":1,"hxg":.7,"axg":1.1})
            with patch("create_prospective_locks.load_matches",return_value=history), \
                 patch("create_prospective_locks.load_supplemental_results",return_value={"status":"SKIPPED","records":[],"counts":{}}), \
                 patch("create_prospective_locks.predict",return_value={"lambda_home":1.2,"lambda_away":.8,"score":"1-0"}):
                result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"STALE_TEAM_HISTORY")
            self.assertFalse((root/"locks").exists())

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
                "source_event_id":"e1","source_snapshot_ids":["snap"],"predictions":{"form":{"score":"1-0"}}}
            lock_forecast(payload,now=kickoff-timedelta(hours=1),root=lock_root)
            espn=p/"espn.json"
            espn.write_text(json.dumps({"created_at_utc":now.isoformat(),"events":[{"event_id":"e1","completed":True,
                "teams":[{"home_away":"home","score":"2"},{"home_away":"away","score":"1"}]}]}))
            result=audit_completed(espn,lock_root,audit_root,now=now)
            self.assertEqual(result["created"],1)
            self.assertTrue((audit_root/"eng-1-e1.json").exists())
            locked=json.loads((lock_root/"eng-1-e1.json").read_text())
            self.assertEqual(locked["predictions"]["form"]["score"],"1-0")


    def test_nine_prior_matches_are_not_locked(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx"; workbook.write_bytes(b"test")
            kickoff=now+timedelta(days=1)
            docs={"rec.json":{"created_at_utc":now.isoformat(),"records":[{"status":"MATCHED","espn_event_id":"e9","league":"Premier League","open_home":"A","open_away":"B"}],"open_matchday_retrieved_at_utc":now.isoformat(),"espn_retrieved_at_utc":now.isoformat()},
              "espn.json":{"created_at_utc":now.isoformat(),"events":[{"event_id":"e9","league_slug":"eng.1","kickoff_utc":kickoff.isoformat(),"status_state":"pre","completed":False}]},
              "open.json":{"created_at_utc":now.isoformat()}}
            for name,obj in docs.items():(root/name).write_text(json.dumps(obj))
            history=[]
            for i in range(9):
                day=now.date()-timedelta(days=9-i)
                history.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c","date":day,"hg":1,"ag":0,"hxg":1.1,"axg":.7})
                history.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b","date":day,"hg":0,"ag":1,"hxg":.7,"axg":1.1})
            with patch("create_prospective_locks.load_matches",return_value=history), \
                 patch("create_prospective_locks.load_supplemental_results",return_value={"status":"SKIPPED","records":[],"counts":{}}), \
                 patch("create_prospective_locks.predict",return_value={"lambda_home":1.2,"lambda_away":.8,"score":"1-0"}):
                result=create_locks(workbook,root/"rec.json",root/"espn.json",root/"open.json",now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"INSUFFICIENT_VERIFIED_HISTORY")
            self.assertFalse((root/"locks").exists())

if __name__=="__main__":
    unittest.main()
