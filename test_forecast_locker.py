import json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from forecast_locker import lock_forecast, audit_result

class LockTests(unittest.TestCase):
    def payload(self):
        now=datetime(2026,12,1,tzinfo=timezone.utc)
        return {"forecast_id":"test-001","created_at_utc":now.isoformat(),
          "kickoff_utc":(now+timedelta(days=1)).isoformat(),"input_cutoff_utc":now.isoformat(),
          "league":"Test League","home":"Home","away":"Away","model_version":"v1",
          "source_snapshot_ids":["snap-1"],"predictions":{"form":{"score":"1-0"},"xg":None,"harman50":None},
          "data_quality":{"xg":"MISSING"}}
    def test_lock_and_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            rec=lock_forecast(self.payload(),now,Path(d))
            self.assertTrue(rec["record_sha256"])
            with self.assertRaises(FileExistsError): lock_forecast(self.payload(),now,Path(d))
    def test_requires_separate_models_and_null_for_unavailable(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            payload=self.payload()
            del payload["predictions"]["xg"]
            with self.assertRaises(ValueError):
                lock_forecast(payload,now,Path(d))
    def test_allows_creation_after_input_cutoff(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            payload=self.payload()
            payload["created_at_utc"]=(now+timedelta(hours=1)).isoformat()
            rec=lock_forecast(payload,now+timedelta(hours=2),Path(d))
            self.assertEqual(rec["created_at_utc"],payload["created_at_utc"])

    def test_rejects_creation_after_lock_time(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            payload=self.payload()
            payload["created_at_utc"]=(now+timedelta(hours=1)).isoformat()
            with self.assertRaises(ValueError):
                lock_forecast(payload,now,Path(d))

    def test_rejects_creation_before_input_cutoff(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            payload=self.payload()
            payload["created_at_utc"]=(now-timedelta(hours=1)).isoformat()
            with self.assertRaises(ValueError):
                lock_forecast(payload,now,Path(d))
    def test_reject_after_kickoff(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,3,tzinfo=timezone.utc)
            with self.assertRaises(ValueError): lock_forecast(self.payload(),now,Path(d))
    def test_audit_separate(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            lock_forecast(self.payload(),now,Path(d)/"locks")
            audit=audit_result("test-001",{"home":1,"away":0},
              audited_at=datetime(2026,12,2,tzinfo=timezone.utc).isoformat(),
              root=Path(d)/"audits",lock_root=Path(d)/"locks")
            self.assertEqual(audit["locked_record_sha256"],json.loads((Path(d)/"locks/test-001.json").read_text())["record_sha256"])

    def test_reject_unsafe_forecast_id(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            payload=self.payload()
            payload["forecast_id"]="../outside"
            with self.assertRaises(ValueError):
                lock_forecast(payload,now,Path(d))

    def test_audit_rejects_tampered_lock(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            lock_dir=Path(d)/"locks"
            lock_forecast(self.payload(),now,lock_dir)
            path=lock_dir/"test-001.json"
            record=json.loads(path.read_text())
            record["league"]="tampered"
            path.write_text(json.dumps(record),encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_result("test-001",{"home":1,"away":0},
                  audited_at=datetime(2026,12,2,tzinfo=timezone.utc).isoformat(),
                  root=Path(d)/"audits",lock_root=lock_dir)

    def test_no_pre_kickoff_audit(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime(2026,12,1,tzinfo=timezone.utc)
            lock_forecast(self.payload(),now,Path(d)/"locks")
            with self.assertRaises(ValueError):
                audit_result("test-001",{"home":1,"away":0},audited_at=now.isoformat(),root=Path(d)/"audits",lock_root=Path(d)/"locks")

if __name__=="__main__": unittest.main()
