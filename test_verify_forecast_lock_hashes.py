import hashlib, json, tempfile, unittest
from pathlib import Path
from verify_forecast_lock_hashes import audit, canonical

class ForecastLockHashAuditTests(unittest.TestCase):
    def test_empty_local_directory_is_not_integrity_failure(self):
        with tempfile.TemporaryDirectory() as td:
            result=audit(Path(td))
        self.assertEqual(result["status"],"NOT_APPLICABLE_NO_LOCAL_LOCK_FILES")
        self.assertEqual(result["decision"],"HOLD")
        self.assertEqual(result["files_checked"],0)

    def test_valid_lock_hash_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            record={"forecast_id":"sample-1","model_version":"v1","predictions":{"form":{"score":"1-0"}}}
            record["record_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
            (root/"sample-1.json").write_text(json.dumps(record),encoding="utf-8")
            result=audit(root)
        self.assertEqual(result["status"],"VERIFIED")
        self.assertEqual(result["passed"],1)
        self.assertEqual(result["failed"],0)

    def test_tampered_lock_remains_hard_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            record={"forecast_id":"sample-1","model_version":"v1","predictions":{"form":{"score":"1-0"}}}
            record["record_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
            record["predictions"]["form"]["score"]="2-0"
            (root/"sample-1.json").write_text(json.dumps(record),encoding="utf-8")
            result=audit(root)
        self.assertEqual(result["status"],"INTEGRITY_FAILURE")
        self.assertEqual(result["failed"],1)

if __name__=="__main__": unittest.main()
