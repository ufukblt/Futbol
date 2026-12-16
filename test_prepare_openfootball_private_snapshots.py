import csv
import json
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from prepare_openfootball_private_snapshots import build, LEAGUES


class OpenFootballPrivateSnapshotsTests(unittest.TestCase):
    def make_inputs(self, root):
        csv_path = root / "results.csv"
        manifest_path = root / "manifest.json"
        rows = []
        for i, league in enumerate(LEAGUES):
            rows.append({
                "date": f"2026-05-{10+i:02d}", "league": league,
                "home": f"{league} Home", "away": f"{league} Away",
                "home_goals": "2", "away_goals": "1",
                "source": "OpenFootball", "season": "2025-26",
            })
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        manifest = {
            "schema": "openfootball-five-league-multiseason-results-v1",
            "license": "CC0-1.0", "season_start": "2014-15",
            "season_end": "2025-26", "total_matches": 5,
            "league_totals": {league: 1 for league in LEAGUES},
            "sources": {league: {"2025-26": {
                "repository": "openfootball/test", "commit": "a" * 40,
                "path": f"{league}/results.txt", "sha256": "b" * 64,
            }} for league in LEAGUES},
        }
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return csv_path, manifest_path

    def test_builds_five_cc0_private_snapshots_with_zero_provider_credits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path, manifest_path = self.make_inputs(root)
            out = root / "out"
            result = build(csv_path, manifest_path, out,
                           now=datetime(2026, 12, 17, tzinfo=timezone.utc))
            payload = json.loads((out / "ingest_payload.json").read_text())
            self.assertEqual(len(payload["snapshots"]), 5)
            self.assertEqual(result["total_rows"], 5)
            self.assertEqual(result["license"], "CC0-1.0")
            for snapshot in payload["snapshots"]:
                self.assertEqual(snapshot["endpoint"], "openfootball_results")
                self.assertEqual(snapshot["credits_charged"], 0)
                self.assertEqual(snapshot["http_status"], 200)
                self.assertRegex(snapshot["payload_sha256"], r"^[0-9a-f]{64}$")
                self.assertLess(snapshot["payload_bytes"], 1_000_000)
            for item in result["snapshots"]:
                self.assertRegex(item["source_snapshot_id"],
                                 r"^openfootball_results:2014_15_to_2025_26:\\d{13}:[0-9a-f]{64}$")

    def test_manifest_row_count_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path, manifest_path = self.make_inputs(root)
            manifest = json.loads(manifest_path.read_text())
            manifest["total_matches"] = 99
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "total does not match"):
                build(csv_path, manifest_path, root / "out")

    def test_non_openfootball_rows_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path, manifest_path = self.make_inputs(root)
            rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
            rows[0]["source"] = "ESPN"
            with csv_path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "unexpected non-OpenFootball"):
                build(csv_path, manifest_path, root / "out")


if __name__ == "__main__":
    unittest.main()
