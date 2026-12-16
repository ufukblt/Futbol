import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from forecast_locker import canonical
from prepare_form_audit_batches import prepare

FORM_VERSION = "form-v1-last5-chronological-freshness-guard"
FORM_SCOPE = "FORM_ONLY_UNTIL_XG_SOURCE_IS_POINT_IN_TIME_AND_RIGHTS_CLEARED"

def write_valid_pair(root: Path, forecast_id="eng-1-123", event_id="123", model_version=FORM_VERSION):
    lock_root = root / "forecast_locks"
    audit_root = root / "post_match_audits"
    lock_root.mkdir(exist_ok=True)
    audit_root.mkdir(exist_ok=True)
    lock = {
        "forecast_id": forecast_id, "source_event_id": event_id, "league": "Premier League",
        "model_version": model_version,
        "input_cutoff_utc": "2026-12-14T18:00:00+00:00",
        "created_at_utc": "2026-12-14T18:05:00+00:00",
        "locked_at_utc": "2026-12-14T18:06:00+00:00",
        "kickoff_utc": "2026-12-14T20:00:00+00:00",
        "source_snapshot_ids": ["openmatchday:1", "espn:1", "reconciliation:1"],
        "predictions": {"form": {"score": "1-0"}, "xg": None, "harman50": None},
        "data_quality": {"model_scope": FORM_SCOPE, "same_day_history_excluded": True},
    }
    lock["record_sha256"] = hashlib.sha256(canonical(lock)).hexdigest()
    (lock_root / f"{forecast_id}.json").write_text(json.dumps(lock), encoding="utf-8")
    audit = {
        "forecast_id": forecast_id,
        "locked_record_sha256": lock["record_sha256"],
        "actual_result": {"home": 2, "away": 0, "source": "ESPN", "source_event_id": event_id,
            "source_snapshot_created_at_utc": "2026-12-14T21:12:00+00:00"},
        "audited_at_utc": "2026-12-14T21:13:00+00:00",
        "note": "Audit only. Locked prediction is not modified.",
    }
    audit["audit_sha256"] = hashlib.sha256(canonical(audit)).hexdigest()
    (audit_root / f"{forecast_id}.json").write_text(json.dumps(audit), encoding="utf-8")
    return lock_root, audit_root, lock, audit

class PrepareFormAuditBatchesTests(unittest.TestCase):
    def test_prepares_only_hash_verified_form_audit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,audit_root,lock,audit=write_valid_pair(root)
            result=prepare(lock_root,audit_root,root/"out",batch_size=10)
            self.assertEqual(result["prepared_audits"],1)
            payload=json.loads((root/"out"/result["batches"][0]).read_text())
            self.assertEqual(payload["schema"],"form-post-match-audits-v1")
            self.assertEqual(payload["audits"][0]["audit_sha256"],audit["audit_sha256"])
            self.assertEqual(lock["record_sha256"],audit["locked_record_sha256"])

    def test_rejects_modified_audit_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,audit_root,_,_=write_valid_pair(root)
            path=audit_root/"eng-1-123.json"
            audit=json.loads(path.read_text())
            audit["actual_result"]["home"]=3
            path.write_text(json.dumps(audit))
            with self.assertRaisesRegex(ValueError,"post-match audit hash verification failed"):
                prepare(lock_root,audit_root,root/"out")

    def test_skips_non_form_model_audits(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            lock_root,audit_root,_,_=write_valid_pair(root,model_version="pitchapi-free-form-xg-harman50-v1")
            result=prepare(lock_root,audit_root,root/"out")
            self.assertEqual(result["prepared_audits"],0)
            self.assertEqual(result["skipped_non_form"][0]["reason"],"NON_FORM_MODEL")

    def test_skips_audit_without_matching_lock_file(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            audit_root=root/"post_match_audits"
            audit_root.mkdir()
            (audit_root/"orphan.json").write_text(json.dumps({"forecast_id":"orphan"}))
            result=prepare(root/"forecast_locks",audit_root,root/"out")
            self.assertEqual(result["prepared_audits"],0)
            self.assertEqual(result["skipped_non_form"][0]["reason"],"LOCK_FILE_NOT_FOUND")

if __name__ == "__main__":
    unittest.main()
