import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from audit_completed_forecasts import audit_completed

class CompletedForecastAuditTests(unittest.TestCase):
    def _fixture(self, root, event_id="123", kickoff="2026-12-14T20:00:00Z"):
        lock_root = root / "forecast_locks"
        lock_root.mkdir(exist_ok=True)
        lock = {"forecast_id": f"eng-1-{event_id}", "source_event_id": event_id, "kickoff_utc": kickoff}
        (lock_root / f"{lock['forecast_id']}.json").write_text(json.dumps(lock), encoding="utf-8")
        return lock_root, lock

    def _espn(self, root, events):
        path = root / "espn.json"
        path.write_text(json.dumps({"created_at_utc":"2026-12-16T12:00:00Z","events":events}), encoding="utf-8")
        return path

    def test_past_kickoff_missing_event_is_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,_=self._fixture(root)
            espn_path=self._espn(root,[])
            result=audit_completed(espn_path,lock_root,root/"audits",
                now=datetime(2026,12,16,12,0,tzinfo=timezone.utc))
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped"],1)
            self.assertEqual(result["skipped_records"][0]["reason"],"PAST_KICKOFF_EVENT_NOT_IN_SNAPSHOT")

    def test_past_kickoff_incomplete_event_is_reported_with_status(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,_=self._fixture(root)
            event={"event_id":"123","completed":False,"status_name":"STATUS_POSTPONED",
                   "status_state":"pre","teams":[]}
            espn_path=self._espn(root,[event])
            result=audit_completed(espn_path,lock_root,root/"audits",
                now=datetime(2026,12,16,12,0,tzinfo=timezone.utc))
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"PAST_KICKOFF_EVENT_NOT_COMPLETED")
            self.assertEqual(result["skipped_records"][0]["event_status"],"STATUS_POSTPONED")

    def test_completed_event_creates_append_only_audit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,lock=self._fixture(root)
            event={"event_id":"123","completed":True,"teams":[
                {"home_away":"home","score":"2"},{"home_away":"away","score":"1"}]}
            espn_path=self._espn(root,[event])
            now=datetime(2026,12,16,12,0,tzinfo=timezone.utc)
            with patch("audit_completed_forecasts.audit_result") as audit:
                result=audit_completed(espn_path,lock_root,root/"audits",now=now)
            self.assertEqual(result["created"],1)
            self.assertEqual(result["created_forecast_ids"],[lock["forecast_id"]])
            args,kwargs=audit.call_args
            self.assertEqual(args[0],lock["forecast_id"])
            self.assertEqual(args[1]["home"],2)
            self.assertEqual(args[1]["away"],1)

    def test_future_missing_event_is_not_reported_as_overdue(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,_=self._fixture(root,kickoff="2026-12-18T20:00:00Z")
            espn_path=self._espn(root,[])
            result=audit_completed(espn_path,lock_root,root/"audits",
                now=datetime(2026,12,16,12,0,tzinfo=timezone.utc))
            self.assertEqual(result["skipped"],0)

if __name__ == "__main__":
    unittest.main()
