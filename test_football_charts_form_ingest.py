import io
import json
import os
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

from scripts import football_charts_form_ingest as ingest


class FootballChartsIngestTests(unittest.TestCase):
    def test_parse_score_accepts_zero_and_two_digit_scores(self):
        self.assertEqual(ingest.parse_score("0:12", "FT"), (0, 12))

    def test_parse_score_rejects_invalid_and_out_of_range_scores(self):
        for value in ("1-0", "x:1", "-1:0", "31:0", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ingest.parse_score(value, "FT")

    def test_optional_half_time_score_keeps_missing_as_null(self):
        self.assertEqual(ingest.parse_optional_ht(None), (None, None))
        self.assertEqual(ingest.parse_optional_ht("bad"), (None, None))

    @patch("scripts.football_charts_form_ingest.time.sleep")
    @patch("scripts.football_charts_form_ingest.urllib.request.urlopen")
    def test_http_json_retries_transient_503_then_succeeds(self, urlopen, sleep):
        error = urllib.error.HTTPError("https://example.test", 503, "unavailable", {}, io.BytesIO(b"retry"))
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"ok": true}'
        response.__enter__.return_value = response
        urlopen.side_effect = [error, response]
        payload, raw = ingest.http_json("https://example.test", {"Accept": "application/json"})
        self.assertEqual(payload, {"ok": True})
        self.assertEqual(raw, b'{"ok": true}')
        sleep.assert_called_once()

    @patch("scripts.football_charts_form_ingest.time.sleep")
    @patch("scripts.football_charts_form_ingest.urllib.request.urlopen")
    def test_http_json_does_not_retry_rate_limit_429(self, urlopen, sleep):
        error = urllib.error.HTTPError("https://example.test", 429, "rate limited", {}, io.BytesIO(b"wait for reset"))
        urlopen.side_effect = error
        with self.assertRaisesRegex(RuntimeError, "HTTP_429"):
            ingest.http_json("https://example.test", {})
        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    @patch.dict(os.environ, {"FOOTBALL_CHARTS_API_KEY": ""}, clear=False)
    def test_main_stops_before_network_when_secret_missing(self):
        with patch("scripts.football_charts_form_ingest.urllib.request.urlopen") as urlopen:
            with self.assertRaisesRegex(SystemExit, "MISSING_GITHUB_SECRET"):
                ingest.main()
        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
