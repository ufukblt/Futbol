import hashlib, json, tempfile, unittest
from pathlib import Path
from audit_source_snapshots import audit_manifest

class SnapshotAuditTests(unittest.TestCase):
    def test_hash_and_nulls_are_audited(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); raw=root/"raw.json"; content=json.dumps({"data":{"x":None,"y":0}}).encode(); raw.write_bytes(content)
            manifest={"schema":"test","records":[{"source":"test","source_key":"one","path":str(raw),
                "retrieved_at_utc":"2026-12-12T00:00:00Z","http_status":200,"sha256":hashlib.sha256(content).hexdigest()}]}
            mp=root/"manifest.json"; mp.write_text(json.dumps(manifest))
            report=audit_manifest(mp)
            self.assertEqual(report["record_count"],1)
            self.assertEqual(report["bad_hash_count"],0)
            self.assertEqual(report["null_leaf_counts"]["data.x"],1)
            self.assertEqual(report["observed_leaf_counts"]["data.y"],1)
    def test_missing_file_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            mp=Path(tmp)/"manifest.json"
            mp.write_text(json.dumps({"records":[{"path":str(Path(tmp)/"missing.json")}]}))
            report=audit_manifest(mp)
            self.assertEqual(report["missing_file_count"],1)

if __name__=="__main__": unittest.main()
