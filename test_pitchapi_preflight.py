import json
import tempfile
import unittest
from pathlib import Path
from pitchapi_preflight import summarize_shot_coverage

class PitchApiPreflightTests(unittest.TestCase):
    def _snapshot(self, root, status, periods):
        raw = root / "raw"
        raw.mkdir()
        items = {
            "matches/m_future": {"data": {"status": status}},
            "matches/m_future/shots": {"data": {"periods": periods}},
        }
        records = []
        for key, payload in items.items():
            path = raw / (key.replace("/", "__") + ".json")
            path.write_text(json.dumps(payload), encoding="utf-8")
            records.append({"source_key": key, "http_status": 200})
        return {"records": records}

    def test_upcoming_fixture_with_empty_shots_is_not_completed_coverage_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self._snapshot(root, "not_started", [])
            result = summarize_shot_coverage(root, manifest)
        self.assertEqual(result["completed_matches_seen"], 0)
        self.assertEqual(result["valid_period_grouped_shot_payloads"], 0)
        self.assertEqual(result["shots_returned"], 0)

    def test_completed_fixture_counts_grouped_shots_and_nonnull_xg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self._snapshot(root, "finished", [{"shots": [
                {"team_id": "home", "expected_goals": 0.2},
                {"team_id": "away", "expected_goals": None},
            ]}])
            result = summarize_shot_coverage(root, manifest)
        self.assertEqual(result["completed_matches_seen"], 1)
        self.assertEqual(result["valid_period_grouped_shot_payloads"], 1)
        self.assertEqual(result["shots_returned"], 2)
        self.assertEqual(result["shots_with_nonnull_expected_goals"], 1)
        self.assertEqual(result["teams_with_shot_data"], 2)

if __name__ == "__main__":
    unittest.main()
