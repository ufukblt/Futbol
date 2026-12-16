import csv
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from create_strikerapi_form_locks import create_locks, LEAGUE_SLUGS


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fixture_inputs(root, include_same_day=False):
    openfootball_csv = root / "openfootball.csv"
    openfootball_rows = []
    for league in LEAGUE_SLUGS:
        openfootball_rows.append({
            "date": "2026-05-01", "league": league,
            "home": "Archive Home", "away": "Archive Away",
            "home_goals": "1", "away_goals": "0",
            "source": "OpenFootball", "season": "2025-26",
        })
    write_csv(openfootball_csv, openfootball_rows, list(openfootball_rows[0]))
    csv_sha = hashlib.sha256(openfootball_csv.read_bytes()).hexdigest()

    retrieved = "2026-12-17T00:00:00.000Z"
    retrieved_ms = int(datetime.fromisoformat(retrieved.replace("Z", "+00:00")).timestamp() * 1000)
    source_snapshots = []
    final_ids, scheduled_ids, open_ids = {}, {}, {}
    for league, slug in LEAGUE_SLUGS.items():
        final_hash = hashlib.sha256((league + "-final").encode()).hexdigest()
        scheduled_hash = hashlib.sha256((league + "-scheduled").encode()).hexdigest()
        final_id = f"strikerapi_list_games:2026_{slug}_final:{retrieved_ms}:{final_hash}"
        scheduled_id = f"strikerapi_list_games:2026_{slug}_scheduled:{retrieved_ms}:{scheduled_hash}"
        open_hash = hashlib.sha256((league + "-openfootball").encode()).hexdigest()
        open_id = f"openfootball_results:2014_15_to_2025_26:{retrieved_ms}:{open_hash}"
        final_ids[league], scheduled_ids[league], open_ids[league] = final_id, scheduled_id, open_id
        source_snapshots.extend([
            {"endpoint": "list_games", "league": league, "identity": f"2026_{slug}_final",
             "retrieved_at_utc": retrieved, "payload_sha256": final_hash},
            {"endpoint": "list_games", "league": league, "identity": f"2026_{slug}_scheduled",
             "retrieved_at_utc": retrieved, "payload_sha256": scheduled_hash},
        ])

    striker_summary = {
        "schema": "strikerapi-rights-cleared-results-fixtures-v1",
        "uses_open_matchday": False, "uses_espn": False,
        "uses_pitchapi": False, "uses_xg_provider": False,
        "source_snapshots": source_snapshots,
    }
    striker_summary_path = root / "striker_summary.json"
    striker_summary_path.write_text(json.dumps(striker_summary), encoding="utf-8")

    open_manifest = {
        "license": "CC0-1.0", "identity": "2014_15_to_2025_26",
        "retrieved_at_utc": retrieved, "csv_sha256": csv_sha,
        "snapshots": [{"league": league, "source_snapshot_id": open_ids[league]}
                      for league in LEAGUE_SLUGS],
    }
    open_manifest_path = root / "openfootball_private_manifest.json"
    open_manifest_path.write_text(json.dumps(open_manifest), encoding="utf-8")

    results = []
    for i in range(5):
        day = f"2026-11-{1 + i * 2:02d}T12:00:00Z"
        results.append({
            "game_id": f"alpha-{i}", "league": "Premier League", "kickoff_utc": day,
            "home": "Alpha FC", "away": f"Opponent A{i}", "home_team_id": "alpha",
            "away_team_id": f"oa{i}", "home_goals": i % 3 + 1, "away_goals": 0,
            "status": "final", "source_snapshot_id": final_ids["Premier League"],
        })
        results.append({
            "game_id": f"beta-{i}", "league": "Premier League", "kickoff_utc": day,
            "home": f"Opponent B{i}", "away": "Beta FC", "home_team_id": f"ob{i}",
            "away_team_id": "beta", "home_goals": 0, "away_goals": i % 2 + 1,
            "status": "final", "source_snapshot_id": final_ids["Premier League"],
        })
    if include_same_day:
        results.append({
            "game_id": "alpha-same-day", "league": "Premier League",
            "kickoff_utc": "2026-12-20T08:00:00Z", "home": "Alpha FC",
            "away": "Same Day Opponent", "home_team_id": "alpha", "away_team_id": "sd",
            "home_goals": 99, "away_goals": 0, "status": "final",
            "source_snapshot_id": final_ids["Premier League"],
        })
    results_path = root / "results.csv"
    write_csv(results_path, results, list(results[0]))

    fixtures = [{
        "game_id": "game-123", "league": "Premier League",
        "kickoff_utc": "2026-12-20T18:00:00Z", "home": "Alpha FC", "away": "Beta FC",
        "home_team_id": "alpha", "away_team_id": "beta", "status": "scheduled",
        "source_snapshot_id": scheduled_ids["Premier League"],
    }]
    fixtures_path = root / "fixtures.csv"
    write_csv(fixtures_path, fixtures, list(fixtures[0]))
    return results_path, fixtures_path, openfootball_csv, striker_summary_path, open_manifest_path


class StrikerApiFormLockTests(unittest.TestCase):
    def run_build(self, root, include_same_day=False):
        results, fixtures, open_csv, striker_summary, open_manifest = fixture_inputs(root, include_same_day)
        lock_root = root / "forecast_locks"
        batch = root / "lock_batch.json"
        summary = create_locks(
            results, fixtures, open_csv, striker_summary, open_manifest,
            lock_root, batch, max_history_age_days=14, max_locks=200,
            now=datetime(2026, 12, 17, 0, 1, tzinfo=timezone.utc),
        )
        return summary, lock_root, batch

    def test_creates_pre_kickoff_rights_cleared_form_lock_with_verified_source_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary, lock_root, batch_path = self.run_build(Path(tmp))
            self.assertEqual(summary["created"], 1)
            self.assertEqual(summary["model_scope"], "FORM_ONLY_STRIKERAPI_OPENFOOTBALL_CC0_RIGHTS_CLEARED")
            record = json.loads((lock_root / "strikerapi-2026-soccer-game-123.json").read_text())
            self.assertEqual(len(record["source_snapshot_ids"]), 3)
            self.assertIsNone(record["predictions"]["xg"])
            self.assertIsNone(record["predictions"]["harman50"])
            self.assertLessEqual(record["input_cutoff_utc"], record["created_at_utc"])
            self.assertLess(record["locked_at_utc"], record["kickoff_utc"])
            batch = json.loads(batch_path.read_text())
            self.assertEqual(len(batch["locks"]), 1)
            wrapper = batch["locks"][0]
            self.assertEqual(wrapper["lock"]["record_sha256"], record["record_sha256"])
            self.assertEqual(hashlib.sha256(wrapper["canonical_json"].encode()).hexdigest(),
                             record["record_sha256"])
            self.assertTrue((lock_root / "rights_cleared_latest_run.json").exists())

    def test_same_day_and_future_results_do_not_change_form_prediction(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            normal, root_a, _ = self.run_build(Path(a), include_same_day=False)
            leaked, root_b, _ = self.run_build(Path(b), include_same_day=True)
            self.assertEqual(normal["created"], 1)
            self.assertEqual(leaked["created"], 1)
            one = json.loads((root_a / "strikerapi-2026-soccer-game-123.json").read_text())
            two = json.loads((root_b / "strikerapi-2026-soccer-game-123.json").read_text())
            self.assertEqual(one["predictions"]["form"], two["predictions"]["form"])

    def test_missing_rights_cleared_snapshot_blocks_lock_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results, fixtures, open_csv, striker_summary, open_manifest = fixture_inputs(root)
            summary = json.loads(striker_summary.read_text())
            summary["source_snapshots"] = [s for s in summary["source_snapshots"]
                                           if s["identity"] != "2026_soccer_final"]
            striker_summary.write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "Missing or duplicate StrikerAPI final snapshot"):
                create_locks(results, fixtures, open_csv, striker_summary, open_manifest,
                             root / "locks", root / "batch.json",
                             now=datetime(2026, 12, 17, 0, 1, tzinfo=timezone.utc))

    def test_unknown_source_flags_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results, fixtures, open_csv, striker_summary, open_manifest = fixture_inputs(root)
            summary = json.loads(striker_summary.read_text())
            summary["uses_espn"] = True
            striker_summary.write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "exclude unapproved sources"):
                create_locks(results, fixtures, open_csv, striker_summary, open_manifest,
                             root / "locks", root / "batch.json",
                             now=datetime(2026, 12, 17, 0, 1, tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
