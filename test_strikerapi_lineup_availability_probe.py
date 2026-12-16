import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from strikerapi_lineup_availability_probe import collect, games_from_schedule, COSTS


class StrikerApiLineupAvailabilityProbeTests(unittest.TestCase):
    def make_caller(self, now, start_balance=500, missing_header=False):
        balance = {"value": start_balance}
        calls = []

        def caller(endpoint, params, api_key):
            calls.append((endpoint, params))
            cost = COSTS[endpoint]
            balance["value"] -= cost
            if endpoint == "get_data_status":
                payload = {"data": {"datasets": []}}
            elif endpoint == "get_schedule":
                slug = params["league"]
                payload = {"data": {"games": [{
                    "game_id": f"{slug}-match-1",
                    "starts_at": (now + timedelta(minutes=60)).isoformat().replace("+00:00", "Z"),
                    "home": {"name": "Home"}, "away": {"name": "Away"},
                }]}}
            elif endpoint == "get_availability":
                payload = {"data": {"players": [{"player_id": "p1", "absent": True}]}}
            else:
                payload = {"data": {"game": {"game_id": params["game_id"]}, "lineups": []}}
            headers = {} if missing_header else {"X-Credits-Remaining": str(balance["value"])}
            return payload, 200, headers

        return caller, calls, balance

    def test_collects_five_leagues_and_preserves_pit_credit_reserve(self):
        now = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
        caller, calls, balance = self.make_caller(now)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("api-key", Path(tmp), max_credits=100,
                              reserve_credits=300, max_lineups=8,
                              lineup_window_minutes=120, now=now, caller=caller)
            self.assertEqual(summary["snapshot_count"], 16)
            self.assertEqual(summary["endpoint_counts"]["get_data_status"], 1)
            self.assertEqual(summary["endpoint_counts"]["get_schedule"], 5)
            self.assertEqual(summary["endpoint_counts"]["get_availability"], 5)
            self.assertEqual(summary["endpoint_counts"]["get_lineups"], 5)
            self.assertEqual(summary["estimated_credits_used"], 86)
            self.assertGreaterEqual(balance["value"], 300)
            ingest = json.loads((Path(tmp) / "ingest_payload.json").read_text())
            self.assertEqual(len(ingest["snapshots"]), 16)
            for row in ingest["snapshots"]:
                self.assertEqual(len(row["payload_sha256"]), 64)
                self.assertGreater(row["payload_bytes"], 0)
            self.assertTrue(all(x[0] != "get_squad" for x in calls))

    def test_missing_credit_header_stops_after_status_probe(self):
        now = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
        caller, calls, _ = self.make_caller(now, missing_header=True)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("api-key", Path(tmp), now=now, caller=caller)
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["snapshot_count"], 1)
            self.assertEqual(summary["stop_reason"], "CREDIT_HEADER_MISSING_STOPPED")

    def test_low_balance_preserves_reserved_pit_credits(self):
        now = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
        caller, calls, balance = self.make_caller(now, start_balance=350)
        with tempfile.TemporaryDirectory() as tmp:
            summary = collect("api-key", Path(tmp), max_credits=100,
                              reserve_credits=300, max_lineups=8,
                              lineup_window_minutes=120, now=now, caller=caller)
            self.assertLessEqual(summary["estimated_credits_used"], 50)
            self.assertGreaterEqual(balance["value"], 300)
            self.assertEqual(summary["stop_reason"], "PER_RUN_CREDIT_CAP")

    def test_schedule_rejects_duplicate_game_ids(self):
        now = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
        game = {"game_id": "same", "starts_at": (now + timedelta(hours=1)).isoformat(),
                "home": {"name": "A"}, "away": {"name": "B"}}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            games_from_schedule({"data": {"games": [game, game]}},
                                "Bundesliga", now)


if __name__ == "__main__":
    unittest.main()
