import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

from merge_pitchapi_history import merge, normalize_row

def row(match_id="m1", observed=None, shot_hash=None, match_hash=None):
    observed = observed or (datetime.now(timezone.utc) - timedelta(minutes=5))
    return {
        "match_id": match_id,
        "league_id": "l_4WFCIZ",
        "league": "Premier League",
        "date": "2026-12-13",
        "time_utc": "2026-12-13T17:00:00Z",
        "status": "finished",
        "home_goals": 2,
        "away_goals": 1,
        "score_complete": True,
        "home_team_id": "h1",
        "home_team": "Home FC",
        "away_team_id": "a1",
        "away_team": "Away FC",
        "home_xg": 1.4,
        "away_xg": 0.8,
        "home_npxg": 1.4,
        "away_npxg": 0.8,
        "npxg_complete": True,
        "home_shots": 12,
        "away_shots": 8,
        "shots_total": 20,
        "source": "pitchapi_shot_expected_goals",
        "observed_at_utc": observed.isoformat().replace("+00:00", "Z"),
        "shot_payload_sha256": shot_hash or "a" * 64,
        "match_payload_sha256": match_hash or "b" * 64,
        "xg_complete": True,
    }

class PitchAPIHistoryMergeTests(unittest.TestCase):
    def test_hash_conflict_is_quarantined_without_selecting_a_version(self):
        older = row(observed=datetime.now(timezone.utc) - timedelta(hours=2))
        newer = row(observed=datetime.now(timezone.utc) - timedelta(hours=1), shot_hash="c" * 64, match_hash="d" * 64)
        with tempfile.TemporaryDirectory() as td:
            current = Path(td) / "current.json"
            history = Path(td) / "history.json"
            current.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [newer]}), encoding="utf-8")
            history.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [older]}), encoding="utf-8")
            result = merge(current, history)
        self.assertEqual(result["matches_normalized"], 0)
        self.assertEqual(result["matches_rejected"], 1)
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["merge_summary"]["payload_hash_conflict_match_ids"], 1)
        self.assertEqual(result["merge_summary"]["quarantined_match_count"], 1)
        conflict = result["merge_summary"]["payload_hash_conflicts"][0]
        self.assertEqual(conflict["match_id"], "m1")
        self.assertEqual(conflict["decision"], "QUARANTINED_NO_VERSION_SELECTED")
        self.assertEqual(len(conflict["versions"]), 2)

    def test_history_reader_quarantine_is_not_reintroduced_by_current_window(self):
        conflict_row = row(match_id="m1")
        safe_row = row(match_id="m2")
        history_payload = {
            "schema": "pitchapi-match-team-xg-v1",
            "matches": [conflict_row],
            "rejections": [{
                "match_id": "m1",
                "reason": "PAYLOAD_HASH_CONFLICT_QUARANTINED",
                "conflicting_versions": [
                    {"shot_payload_sha256": "a" * 64, "match_payload_sha256": "b" * 64},
                    {"shot_payload_sha256": "c" * 64, "match_payload_sha256": "b" * 64},
                ],
            }],
        }
        with tempfile.TemporaryDirectory() as td:
            current = Path(td) / "current.json"
            history = Path(td) / "history.json"
            current.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [conflict_row, safe_row]}), encoding="utf-8")
            history.write_text(json.dumps(history_payload), encoding="utf-8")
            result = merge(current, history)
        self.assertEqual([x["match_id"] for x in result["matches"]], ["m2"])
        self.assertEqual(result["merge_summary"]["quarantined_match_ids"], ["m1"])
        self.assertEqual(result["merge_summary"]["payload_hash_conflict_match_ids"], 1)
        self.assertEqual(result["rejections"][0]["reason"], "PAYLOAD_HASH_CONFLICT_QUARANTINED")

    def test_match_summary_hash_change_also_quarantines_even_when_shot_hash_matches(self):
        older = row(observed=datetime.now(timezone.utc) - timedelta(hours=2))
        newer = row(observed=datetime.now(timezone.utc) - timedelta(hours=1), shot_hash="a" * 64, match_hash="d" * 64)
        with tempfile.TemporaryDirectory() as td:
            current = Path(td) / "current.json"
            history = Path(td) / "history.json"
            current.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [newer]}), encoding="utf-8")
            history.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [older]}), encoding="utf-8")
            result = merge(current, history)
        self.assertEqual(result["matches_normalized"], 0)
        self.assertEqual(result["merge_summary"]["quarantined_match_count"], 1)

    def test_identical_source_hashes_collapse_without_conflict(self):
        older = row(observed=datetime.now(timezone.utc) - timedelta(hours=2))
        newer = row(observed=datetime.now(timezone.utc) - timedelta(hours=1))
        with tempfile.TemporaryDirectory() as td:
            current = Path(td) / "current.json"
            history = Path(td) / "history.json"
            current.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [newer]}), encoding="utf-8")
            history.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [older]}), encoding="utf-8")
            result = merge(current, history)
        self.assertEqual(result["matches_normalized"], 1)
        self.assertEqual(result["merge_summary"]["payload_hash_conflict_match_ids"], 0)
        self.assertEqual(result["matches"][0]["shot_payload_sha256"], "a" * 64)

    def test_verified_payload_revision_audit_is_preserved_without_quarantine(self):
        latest = row(match_id="m1", observed=datetime.now(timezone.utc) - timedelta(minutes=1))
        audit = {
            "match_id": "m1",
            "decision": "LATEST_VERSION_VERIFIED_BY_EXACT_HASH_SHOT_COUNTS_AND_XG",
            "version_count": 2,
            "latest_validation": {"valid": True, "exact_hash_shot_rows": 20},
        }
        history_payload = {
            "schema": "pitchapi-match-team-xg-v1",
            "matches": [latest],
            "revision_resolutions": [audit],
            "rejections": [],
        }
        with tempfile.TemporaryDirectory() as td:
            current = Path(td) / "current.json"
            history = Path(td) / "history.json"
            current.write_text(json.dumps({"schema": "pitchapi-match-team-xg-v1", "matches": [latest]}), encoding="utf-8")
            history.write_text(json.dumps(history_payload), encoding="utf-8")
            result = merge(current, history)
        self.assertEqual(result["matches_normalized"], 1)
        self.assertEqual(result["merge_summary"]["quarantined_match_count"], 0)
        self.assertEqual(result["merge_summary"]["verified_payload_revision_match_ids"], 1)
        self.assertEqual(result["merge_summary"]["verified_payload_revision_audits"][0]["match_id"], "m1")
        self.assertTrue(result["merge_summary"]["verified_payload_revision_audits"][0]["latest_validation"]["valid"])

    def test_future_observation_is_rejected(self):
        future = row(observed=datetime.now(timezone.utc) + timedelta(hours=1))
        normalized, reason = normalize_row(future, datetime.now(timezone.utc))
        self.assertIsNone(normalized)
        self.assertEqual(reason, "OBSERVED_IN_FUTURE")

    def test_incomplete_xg_is_rejected(self):
        incomplete = row()
        incomplete["xg_complete"] = False
        normalized, reason = normalize_row(incomplete, datetime.now(timezone.utc))
        self.assertIsNone(normalized)
        self.assertEqual(reason, "XG_INCOMPLETE")

if __name__ == "__main__":
    unittest.main()
