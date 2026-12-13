import unittest
from unittest.mock import patch
import openfootapi_acceptance_probe as probe


class OpenFootAPIAcceptanceTests(unittest.TestCase):
    def test_meta_sources_and_generated_timestamp_are_extracted(self):
        payload = {"data": [], "meta": {
            "generatedAt": "2026-12-13T10:00:00Z",
            "requestId": "req-1",
            "access": {"plan": "developer"},
            "sources": [{"name": "FotMob", "license": "provider-terms",
                         "url": "https://example.test/source", "updatedAt": "2026-12-13T09:30:00Z"}],
        }}
        meta = probe.extract_meta(payload)
        self.assertEqual(meta["generated_at_utc"], "2026-12-13T10:00:00Z")
        self.assertEqual(meta["source_names"], ["FotMob"])
        self.assertEqual(meta["source_licenses"], ["provider-terms"])
        self.assertEqual(meta["access_plan"], "developer")
        self.assertTrue(meta["source_record_timestamp_present"])
        self.assertEqual(meta["source_record_timestamps_utc"], ["2026-12-13T09:30:00Z"])

    def test_naive_source_timestamp_is_not_accepted(self):
        payload = {"meta": {"generatedAt": "2026-12-13T10:00:00", "sources": []}}
        self.assertIsNone(probe.extract_meta(payload)["generated_at_utc"])

    def test_missing_shot_xg_is_not_zero_or_complete(self):
        payload = {"data": {"shots": [{"xg": 0.2}, {"result": "Goal"}]}}
        result = probe.xg_shape(payload)
        self.assertEqual(result, {"shot_rows": 2, "shots_with_xg": 1, "xg_complete": False})

    def test_lineup_requires_both_sides_confirmed(self):
        payload = {"data": {"home": {"confirmed": True},
                            "away": {"confirmed": False, "type": "predicted"}}}
        self.assertEqual(probe.lineup_shape(payload), "PREDICTED")
        payload["data"]["away"] = {"confirmed": True}
        self.assertEqual(probe.lineup_shape(payload), "CONFIRMED")

    @patch("openfootapi_acceptance_probe.request_json")
    @patch("openfootapi_acceptance_probe.time.sleep")
    def test_five_league_probe_uses_catalog_ids_and_sanitizes_match_ids(self, mock_sleep, mock_request):
        catalog = {"data": [{"id": cid, "license": "CC0"} for cid in probe.LEAGUES.values()]}
        matches = {"data": [{"id": "private-match-id", "status": "finished",
                             "kickoffAt": "2026-12-12T10:00:00Z"}]}

        def fake_request(path, key, timeout=25):
            if path == "/v1/competitions":
                return ({"http_status": 200, "captured_at_utc": "2026-12-13T10:00:00Z"}, catalog)
            if path.startswith("/v1/matches?"):
                return ({"http_status": 200, "captured_at_utc": "2026-12-13T10:00:00Z"}, matches)
            return ({"http_status": 404, "error_code": "feature_not_available",
                     "captured_at_utc": "2026-12-13T10:00:00Z"},
                    {"error": {"code": "feature_not_available"}})

        mock_request.side_effect = fake_request
        report = probe.run_probe("test", "2026/27", 1, 0)
        self.assertEqual(set(report["by_league"]), set(probe.LEAGUES))
        self.assertEqual(report["request_count"], 1 + 5 + 5 * 3)
        self.assertNotIn("private-match-id", str(report))
        self.assertFalse(report["raw_payloads_persisted"])
        self.assertEqual(report["by_league"]["Premier League"]["licence_status"], "METADATA_PRESENT")
        match_record = report["by_league"]["Premier League"]["match_records"][0]
        self.assertEqual(len(match_record["match_id_sha256"]), 64)
        self.assertNotIn("private-match-id", str(match_record))
        self.assertEqual(set(match_record["endpoints"]), {"xg", "lineups", "events"})


if __name__ == "__main__":
    unittest.main()
