import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from extract_espn_lineups import extract_lineup, load_verified_summary

def make_side(side):
    return {
        "homeAway": side,
        "roster": [
            {"starter": True, "athlete": {"id": str(i), "displayName": f"{side} player {i}"},
             "position": {"displayName": "Forward"}, "jersey": str(i)}
            for i in range(11)
        ],
    }

def make_summary(state="pre"):
    return {
        "header": {"competitions": [{"status": {"type": {"state": state, "completed": False}}}]},
        "rosters": [make_side("home"), make_side("away")],
    }

def make_record():
    return {"kickoff_utc": "2026-12-20T15:00:00Z", "retrieved_at_utc": "2026-12-20T14:00:00Z"}

class ESPNLineupExtractionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = {"home_team": "Home FC", "away_team": "Away FC"}

    def test_accepts_exactly_eleven_confirmed_starters_before_kickoff(self):
        value, reason = extract_lineup(make_summary(), self.fixture, make_record())
        self.assertEqual(reason, "CONFIRMED")
        self.assertIsNotNone(value)
        self.assertEqual(value.count('"athlete_id"'), 22)

    def test_rejects_roster_without_starters(self):
        summary = make_summary()
        summary["rosters"][0]["roster"] = []
        value, reason = extract_lineup(summary, self.fixture, make_record())
        self.assertIsNone(value)
        self.assertEqual(reason, "NOT_EXACTLY_11_STARTERS_EACH")

    def test_rejects_after_kickoff(self):
        record = make_record()
        record["retrieved_at_utc"] = "2026-12-20T15:01:00Z"
        value, reason = extract_lineup(make_summary(), self.fixture, record)
        self.assertIsNone(value)
        self.assertEqual(reason, "NOT_PRE_KICKOFF")

    def test_rejects_non_scheduled_event(self):
        value, reason = extract_lineup(make_summary("in"), self.fixture, make_record())
        self.assertIsNone(value)
        self.assertEqual(reason, "EVENT_NOT_SCHEDULED")

    def test_rejects_duplicate_player_identity(self):
        summary = make_summary()
        summary["rosters"][0]["roster"][1]["athlete"]["id"] = "0"
        value, reason = extract_lineup(summary, self.fixture, make_record())
        self.assertIsNone(value)
        self.assertEqual(reason, "INVALID_STARTER_IDENTITY")

    def test_verified_summary_requires_matching_sha256_and_byte_count(self):
        payload = json.dumps(make_summary(), separators=(",", ":"), sort_keys=True).encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.json"
            path.write_bytes(payload)
            record = {"sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}
            parsed, status = load_verified_summary(path, record)
            self.assertEqual(status, "VERIFIED")
            self.assertEqual(parsed["header"]["competitions"][0]["status"]["type"]["state"], "pre")

    def test_verified_summary_rejects_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.json"
            path.write_text("{}", encoding="utf-8")
            parsed, status = load_verified_summary(path, {"sha256": "0" * 64, "bytes": 2})
            self.assertIsNone(parsed)
            self.assertEqual(status, "SUMMARY_SHA256_MISMATCH")

    def test_verified_summary_rejects_missing_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.json"
            path.write_text("{}", encoding="utf-8")
            parsed, status = load_verified_summary(path, {})
            self.assertIsNone(parsed)
            self.assertEqual(status, "SUMMARY_HASH_MISSING_OR_INVALID")

if __name__ == "__main__":
    unittest.main()
