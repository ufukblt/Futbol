import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pitchapi_manifest_integrity as integrity


class PitchApiManifestIntegrityTests(unittest.TestCase):
    def make_snapshot(self, root: Path):
        raw_dir = root / "raw"
        raw_dir.mkdir()
        payload = b'{"data":{"id":"match-1"}}'
        key = "matches/match-1"
        (raw_dir / "matches__match-1.json").write_bytes(payload)
        record = {
            "source_key": key,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "bytes": len(payload),
            "http_status": 200,
        }
        (root / "manifest.json").write_text(
            json.dumps({"records": [record], "errors": []}), encoding="utf-8"
        )
        return record, payload

    def test_verifies_raw_payload_digest_and_byte_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            result = integrity.verify(root)
            self.assertTrue(result["integrity_pass"])
            self.assertEqual(result["records_verified"], 1)

    def test_detects_sha256_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record, _ = self.make_snapshot(root)
            record["sha256"] = "0" * 64
            (root / "manifest.json").write_text(json.dumps({"records": [record]}))
            result = integrity.verify(root)
            self.assertFalse(result["integrity_pass"])
            self.assertEqual(result["sha256_mismatches"], 1)

    def test_detects_missing_raw_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            (root / "raw" / "matches__match-1.json").unlink()
            result = integrity.verify(root)
            self.assertFalse(result["integrity_pass"])
            self.assertEqual(result["missing_raw_payloads"], 1)

    def test_detects_duplicate_source_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record, _ = self.make_snapshot(root)
            (root / "manifest.json").write_text(
                json.dumps({"records": [record, record]})
            )
            result = integrity.verify(root)
            self.assertFalse(result["integrity_pass"])
            self.assertEqual(result["invalid_manifest_records"], 1)


if __name__ == "__main__":
    unittest.main()
