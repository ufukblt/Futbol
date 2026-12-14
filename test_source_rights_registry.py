import csv
import unittest
from pathlib import Path


class SourceRightsRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path(__file__).with_name("source_rights_registry.csv")
        with cls.path.open("r", encoding="utf-8-sig", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_registry_has_required_columns_and_rows(self):
        required = {
            "source_id", "source_name", "role", "latest_verified_data_utc",
            "training_rights", "commercial_use", "redistribution_rights",
            "rights_status", "operational_status", "independence_rule", "decision",
        }
        with self.path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            self.assertTrue(required.issubset(set(reader.fieldnames or [])))
        self.assertGreaterEqual(len(self.rows), 8)


    def test_every_csv_row_has_exact_header_width(self):
        with self.path.open("r", encoding="utf-8-sig", newline="") as handle:
            parsed = list(csv.reader(handle))
        self.assertTrue(parsed)
        width = len(parsed[0])
        malformed = [(index + 1, len(row)) for index, row in enumerate(parsed[1:]) if len(row) != width]
        self.assertEqual(malformed, [], f"Malformed CSV row widths: {malformed}")

    def test_source_ids_are_unique_and_required_gates_are_filled(self):
        ids = [row["source_id"] for row in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for row in self.rows:
            for field in ("source_id", "rights_status", "operational_status", "independence_rule", "decision"):
                self.assertTrue(row[field].strip(), f"{row['source_id']} missing {field}")

    def test_xgtables_is_blocked_until_written_permission(self):
        row = next(row for row in self.rows if row["source_id"] == "xgtables_sportmonks")
        self.assertEqual(row["rights_status"], "BLOCKED_PENDING_WRITTEN_PERMISSION")
        self.assertEqual(row["operational_status"], "DO_NOT_AUTOMATE_OR_REDISTRIBUTE")

    def test_provider_tracks_remain_separate(self):
        for source_id in ("xgmind_public_archive", "elevenfooty_dataset", "pitchapi_private"):
            row = next(row for row in self.rows if row["source_id"] == source_id)
            self.assertTrue(row["independence_rule"].strip())
        self.assertNotEqual(
            next(row for row in self.rows if row["source_id"] == "xgmind_public_archive")["source_id"],
            next(row for row in self.rows if row["source_id"] == "elevenfooty_dataset")["source_id"],
        )


if __name__ == "__main__":
    unittest.main()
