import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from prepare_pit_targets import prepare


FIELDS = [
    "match_key", "league", "kickoff_utc", "home_team", "away_team",
    "is_completed", "espn_reconciliation_eligible", "espn_event_id",
]


class PreparePITTargetsTests(unittest.TestCase):
    def write_fixtures(self, path, rows):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def rows(self):
        return [
            {
                "match_key": str(i), "league": league,
                "kickoff_utc": f"2026-12-{20+i:02d}T15:00:00Z",
                "home_team": f"{league} Home", "away_team": f"{league} Away",
                "is_completed": "false", "espn_reconciliation_eligible": "true",
                "espn_event_id": f"event-{i}",
            }
            for i, league in enumerate((
                "Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"
            ))
        ]

    def test_selects_one_future_reconciled_fixture_per_league(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "fixtures.csv"
            output = Path(directory) / "targets.csv"
            self.write_fixtures(source, self.rows())
            result = prepare(
                source, output,
                now=datetime(2026, 12, 13, tzinfo=timezone.utc),
            )
            self.assertEqual(result["status"], "READY")
            self.assertEqual(result["leagues_selected"], 5)
            self.assertEqual(result["unique_target_clubs"], 10)
            with output.open(encoding="utf-8", newline="") as stream:
                targets = list(csv.DictReader(stream))
            self.assertEqual(len(targets), 5)
            self.assertEqual({row["league"] for row in targets}, set((
                "Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"
            )))

    def test_unreconciled_or_completed_fixture_is_not_selected(self):
        rows = self.rows()
        rows[0]["espn_reconciliation_eligible"] = "false"
        rows[1]["is_completed"] = "true"
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "fixtures.csv"
            output = Path(directory) / "targets.csv"
            self.write_fixtures(source, rows)
            with self.assertRaisesRegex(ValueError, "no upcoming ESPN-reconciled fixture"):
                prepare(source, output, now=datetime(2026, 12, 13, tzinfo=timezone.utc))

    def test_missing_event_id_is_not_treated_as_reconciled(self):
        rows = self.rows()
        rows[2]["espn_event_id"] = ""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "fixtures.csv"
            output = Path(directory) / "targets.csv"
            self.write_fixtures(source, rows)
            with self.assertRaisesRegex(ValueError, "Bundesliga"):
                prepare(source, output, now=datetime(2026, 12, 13, tzinfo=timezone.utc))

    def test_same_day_soon_to_kickoff_fixture_is_excluded_by_lead_time(self):
        rows = self.rows()
        rows[0]["kickoff_utc"] = "2026-12-13T00:10:00Z"
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "fixtures.csv"
            output = Path(directory) / "targets.csv"
            self.write_fixtures(source, rows)
            with self.assertRaisesRegex(ValueError, "Premier League"):
                prepare(source, output, now=datetime(2026, 12, 13, tzinfo=timezone.utc))

    def test_timezone_naive_now_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "fixtures.csv"
            output = Path(directory) / "targets.csv"
            self.write_fixtures(source, self.rows())
            with self.assertRaisesRegex(ValueError, "timezone-aware"):
                prepare(source, output, now=datetime(2026, 12, 13))


if __name__ == "__main__":
    unittest.main()
