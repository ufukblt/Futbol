import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pitchapi_collector as pc

class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self.raw = json.dumps(payload).encode()
        self.status = status
        self.headers = headers or {}
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.raw

class PitchAPICollectorTests(unittest.TestCase):
    @patch("pitchapi_collector.urlopen")
    def test_collect_persists_raw_payloads_and_manifest(self, mocked):
        responses = [
            FakeResponse({"data": {"matches": [{"id": "m_123456", "league": "Premier League", "home_team": {"id": "t_home", "name": "Arsenal"}, "away_team": {"id": "t_away", "name": "Chelsea"}, "kickoff_utc": "2026-12-12T15:00:00Z", "stage": "league", "status": "FT"}]}}),
            FakeResponse({"data": {"id": "m_123456"}}),
            FakeResponse({"data": {"shots": []}}),
            FakeResponse({"data": {"home": {"confirmed": False, "lineup_type": "predicted"}}}),
            FakeResponse({"data": {"stats": []}}),
            FakeResponse({"data": {"events": []}}),
            FakeResponse({"data": {"players": []}}),
            FakeResponse({"error": {"code": "ANALYTICS_UNAVAILABLE", "message": "not ready"}}),
        ]
        mocked.side_effect = responses
        with tempfile.TemporaryDirectory() as tmp:
            manifest = pc.collect(date(2026, 12, 12), date(2026, 12, 12), Path(tmp), "test-key", delay=0)
            self.assertEqual(manifest["matches_seen"], 1)
            self.assertEqual(len(manifest["records"]), 8)
            self.assertEqual(manifest["match_index"][0]["home_team_id"], "t_home")
            self.assertEqual(manifest["match_index"][0]["away_team_id"], "t_away")
            self.assertEqual(manifest["match_index"][0]["league"], "Premier League")
            self.assertTrue(manifest["match_index"][0]["completed"])
            self.assertTrue((Path(tmp) / "manifest.json").exists())
            lineup_record = next(x for x in manifest["records"] if x["source_key"].endswith("/lineups"))
            saved = json.loads(Path(lineup_record["path"]).read_text())
            self.assertFalse(saved["data"]["home"]["confirmed"])
            self.assertEqual(saved["data"]["home"]["lineup_type"], "predicted")
            self.assertEqual(len(lineup_record["sha256"]), 64)

    def test_only_five_major_leagues_are_accepted(self):
        self.assertTrue(pc.is_target_league({"league":{"name":"Premier League"}}))
        self.assertTrue(pc.is_target_league({"competition":"La Liga"}))
        self.assertFalse(pc.is_target_league({"league":"Championship"}))
        self.assertFalse(pc.is_target_league({"id":"m_123456"}))
    @patch("pitchapi_collector.urlopen")
    def test_404_is_preserved_as_unclassified_not_zero(self, mocked):
        from urllib.error import HTTPError
        import io
        mocked.side_effect = HTTPError("https://api.pitchapi.dev/v1/matches/x", 404, "Not Found", {}, io.BytesIO(b'{"error":"missing"}'))
        payload, status, _ = pc.request_json("/matches/x", "test-key")
        self.assertEqual(status, 404)
        self.assertEqual(payload["_collector_status"], "HTTP_404_UNCLASSIFIED")


    def test_probe_window_is_capped_to_protect_free_quota(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"45-day"):
                pc.collect(date(2026, 1, 1), date(2026, 3, 1), Path(tmp), "test-key", delay=0)

if __name__ == "__main__":
    unittest.main()
