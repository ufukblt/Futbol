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
            FakeResponse({"data": {"matches": [{"id": "m_123456", "league": {"id": "l_4WFCIZ", "name": "Premier League"}}]}}),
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
            self.assertTrue((Path(tmp) / "manifest.json").exists())
            lineup_record = next(x for x in manifest["records"] if x["source_key"].endswith("/lineups"))
            saved = json.loads(Path(lineup_record["path"]).read_text())
            self.assertFalse(saved["data"]["home"]["confirmed"])
            self.assertEqual(saved["data"]["home"]["lineup_type"], "predicted")
            self.assertEqual(len(lineup_record["sha256"]), 64)

    @patch("pitchapi_collector.urlopen")
    def test_upcoming_filter_is_preserved_across_multiple_days(self, mocked):
        mocked.side_effect = [
            FakeResponse({"data": {"matches": []}}),
            FakeResponse({"data": {"matches": []}})
        ]
        with tempfile.TemporaryDirectory() as tmp:
            manifest = pc.collect(
                date(2026, 12, 14), date(2026, 12, 15),
                Path(tmp), "test-key", delay=0, endpoints=("summary",),
                fixture_status="upcoming"
            )
        urls = [call.args[0].full_url for call in mocked.call_args_list]
        self.assertEqual(len(urls), 2)
        self.assertTrue(all("status=upcoming" in url for url in urls))
        self.assertEqual(manifest["matches_seen"], 0)


    def test_date_index_rate_limit_writes_failure_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("pitchapi_collector.request_json", side_effect=pc.PitchAPIError(
                "RATE_LIMIT status=429 retry_after=60 body=daily quota exceeded"
            )):
                manifest = pc.collect(
                    date(2026, 12, 14), date(2026, 12, 16),
                    Path(tmp), "test-key", delay=0, endpoints=("lineups",),
                    fixture_status="upcoming"
                )
            saved_path = Path(tmp) / "manifest.json"
            self.assertTrue(saved_path.exists())
            saved = json.loads(saved_path.read_text())
            self.assertTrue(saved["stopped_on_rate_limit"])
            self.assertEqual(saved["rate_limit_stage"], "fixture_date_index")
            self.assertEqual(saved["matches_seen"], 0)
            self.assertEqual(len(saved["errors"]), 1)
            self.assertIn("status=429", saved["errors"][0]["error"])

    @patch("pitchapi_collector.urlopen")
    def test_lineup_window_skips_distant_fixture_but_keeps_summary(self, mocked):
        mocked.side_effect = [
            FakeResponse({"data":{"matches":[{"id":"m_far","league":{"id":"l_4WFCIZ","name":"Premier League"}}]}}),
            FakeResponse({"data":{"id":"m_far","date":"2099-01-01","time_utc":"12:00:00"}}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            manifest = pc.collect(date(2026,12,14), date(2026,12,14), Path(tmp), "test-key",
                delay=0, endpoints=("summary","lineups"), fixture_status="upcoming", lineup_max_hours=48)
        urls=[call.args[0].full_url for call in mocked.call_args_list]
        self.assertEqual(len(urls),2)
        self.assertTrue(urls[1].endswith("/matches/m_far"))
        self.assertEqual(manifest["lineups_skipped_outside_window"],1)
        self.assertFalse(any(x["source_key"].endswith("/lineups") for x in manifest["records"]))

    def test_lineup_window_fails_closed_without_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "requires the summary"):
                pc.collect(date(2026,12,14), date(2026,12,14), Path(tmp), "test-key",
                    delay=0, endpoints=("lineups",), fixture_status="upcoming", lineup_max_hours=48)

    def test_invalid_fixture_status_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "--status"):
                pc.collect(
                    date(2026, 12, 14), date(2026, 12, 14),
                    Path(tmp), "test-key", delay=0, endpoints=("summary",),
                    fixture_status="future-ish"
                )

    def test_only_five_major_leagues_are_accepted(self):
        self.assertTrue(pc.is_target_league({"league":{"id":"l_4WFCIZ","name":"Premier League"}}))
        self.assertTrue(pc.is_target_league({"league":{"id":"l_0ErfuF","name":"LaLiga"}}))
        self.assertFalse(pc.is_target_league({"league":{"id":"l_46aZMC","name":"Premier League"}}))
        self.assertFalse(pc.is_target_league({"league":{"name":"Premier League"}}))
        self.assertFalse(pc.is_target_league({"competition":"La Liga"}))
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

if __name__ == "__main__":
    unittest.main()
