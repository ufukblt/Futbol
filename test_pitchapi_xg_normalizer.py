import hashlib, json, tempfile, unittest
from pathlib import Path
import pitchapi_xg_normalizer as nx

class PitchApiXgNormalizerTests(unittest.TestCase):
    def make_snapshot(self, root, shot_values=(0.2, 0.3), status="finished"):
        rawdir = root / "raw"
        rawdir.mkdir()
        payloads = {
            "matches/m_ABC123": {"data": {
                "id": "m_ABC123", "status": status, "date": "2026-12-12", "score_home": 1, "score_away": 0,
                "time_utc": "2026-12-12T18:00:00Z",
                "league": {"id": "l_4WFCIZ", "name": "Premier League"},
                "home_team": {"id": "t_HOME", "name": "Home FC"},
                "away_team": {"id": "t_AWAY", "name": "Away FC"}}},
            "matches/m_ABC123/shots": {"data": {"periods": [
                {"period": "FirstHalf", "shots": [
                    {"team_id": "t_HOME", "expected_goals": shot_values[0], "situation": "RegularPlay"},
                    {"team_id": "t_AWAY", "expected_goals": shot_values[1], "situation": "RegularPlay"}]}]}}
        }
        records = []
        for key, payload in payloads.items():
            raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
            (rawdir / (key.replace("/", "__") + ".json")).write_bytes(raw)
            records.append({"source_key": key, "http_status": 200,
                            "sha256": hashlib.sha256(raw).hexdigest(),
                            "retrieved_at_utc": "2026-12-13T12:00:00Z"})
        (root / "manifest.json").write_text(json.dumps({
            "window": {"from": "2026-12-12", "to": "2026-12-13"},
            "records": records}), encoding="utf-8")

    def test_normalizes_home_away_xg_from_grouped_periods(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 1)
            row = result["matches"][0]
            self.assertEqual(row["home_team_id"], "t_HOME")
            self.assertEqual(row["away_team_id"], "t_AWAY")
            self.assertEqual(row["home_goals"], 1)
            self.assertEqual(row["away_goals"], 0)
            self.assertTrue(row["score_complete"])
            self.assertAlmostEqual(row["home_xg"], 0.2)
            self.assertAlmostEqual(row["away_xg"], 0.3)
            self.assertTrue(row["xg_complete"])
            self.assertTrue(row["npxg_complete"])
            self.assertAlmostEqual(row["home_npxg"], 0.2)
            self.assertAlmostEqual(row["away_npxg"], 0.3)
            self.assertEqual(row["home_penalty_xg"], 0.0)
            self.assertEqual(len(result["shots"]), 2)
            self.assertEqual(result["shots"][0]["team_id"], "t_HOME")
            self.assertAlmostEqual(result["shots"][0]["expected_goals"], 0.2)
            self.assertEqual(result["shots"][0]["shot_key"], "0:noid:0")
            self.assertTrue(result["shots"][0]["shot_payload_sha256"])

    def test_penalty_xg_is_excluded_from_npxg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root, (0.79, 0.3))
            shot_path = root / "raw" / "matches__m_ABC123__shots.json"
            shots = json.loads(shot_path.read_text())
            shots["data"]["periods"][0]["shots"][0]["situation"] = "Penalty"
            raw = json.dumps(shots, separators=(",", ":"), sort_keys=True).encode()
            shot_path.write_bytes(raw)
            manifest = json.loads((root / "manifest.json").read_text())
            rec = next(x for x in manifest["records"] if x["source_key"].endswith("/shots"))
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            row = nx.normalize(root)["matches"][0]
            self.assertAlmostEqual(row["home_xg"], 0.79)
            self.assertAlmostEqual(row["home_npxg"], 0.0)
            self.assertAlmostEqual(row["home_penalty_xg"], 0.79)

    def test_non_target_competition_with_same_display_name_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            summary_path = root / "raw" / "matches__m_ABC123.json"
            summary = json.loads(summary_path.read_text())
            summary["data"]["league"]["id"] = "l_46aZMC"  # Egypt Premier League
            raw = json.dumps(summary, separators=(",", ":"), sort_keys=True).encode()
            summary_path.write_bytes(raw)
            manifest = json.loads((root / "manifest.json").read_text())
            rec = next(x for x in manifest["records"] if x["source_key"] == "matches/m_ABC123")
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 0)
            self.assertEqual(result["rejections"][0]["reason"], "NON_TARGET_COMPETITION_ID")

    def test_null_xg_is_rejected_not_converted_to_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root, (None, 0.3))
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 0)
            self.assertEqual(result["rejections"][0]["reason"], "INCOMPLETE_SHOT_COVERAGE")

    def test_empty_shot_feed_is_not_interpreted_as_zero_xg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            p = root / "raw" / "matches__m_ABC123__shots.json"
            p.write_text(json.dumps({"data": {"periods": []}}), encoding="utf-8")
            records = json.loads((root / "manifest.json").read_text())
            shot_record = next(x for x in records["records"] if x["source_key"].endswith("/shots"))
            shot_record["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
            (root / "manifest.json").write_text(json.dumps(records), encoding="utf-8")
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 0)
            self.assertEqual(result["rejections"][0]["reason"], "NO_SHOTS_REPORTED")

    def test_unfinished_match_is_not_ingested(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root, status="not_started")
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 0)
            self.assertEqual(result["rejections"][0]["reason"], "MATCH_NOT_FINISHED")

    def test_payload_hash_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            p = root / "raw" / "matches__m_ABC123__shots.json"
            p.write_text('{"data":{"periods":[]}}', encoding="utf-8")
            with self.assertRaises(ValueError):
                nx.normalize(root)

    def test_schema_unavailable_rejection_contains_structure_only_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            shot_path = root / "raw" / "matches__m_ABC123__shots.json"
            shot_path.write_text(json.dumps({"data": {"shot_events": [{"team_id": "t_HOME", "xg": 0.2}]}}), encoding="utf-8")
            manifest = json.loads((root / "manifest.json").read_text())
            rec = next(x for x in manifest["records"] if x["source_key"].endswith("/shots"))
            rec["sha256"] = hashlib.sha256(shot_path.read_bytes()).hexdigest()
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = nx.normalize(root)
            rejection = result["rejections"][0]
            self.assertEqual(rejection["reason"], "SHOT_SCHEMA_INVALID")
            self.assertEqual(rejection["payload_shape"]["data_keys"], ["shot_events"])
            self.assertEqual(rejection["payload_shape"]["shot_events_type"], "list")
            self.assertNotIn("t_HOME", json.dumps(rejection))
            self.assertNotIn("0.2", json.dumps(rejection))

    def test_null_periods_are_classified_as_data_unavailable_not_schema_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_snapshot(root)
            shot_path = root / "raw" / "matches__m_ABC123__shots.json"
            shot_path.write_text(json.dumps({"data": {"match_id": "m_ABC123", "periods": None}}), encoding="utf-8")
            manifest = json.loads((root / "manifest.json").read_text())
            rec = next(x for x in manifest["records"] if x["source_key"].endswith("/shots"))
            rec["sha256"] = hashlib.sha256(shot_path.read_bytes()).hexdigest()
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = nx.normalize(root)
            self.assertEqual(result["matches_normalized"], 0)
            rejection = result["rejections"][0]
            self.assertEqual(rejection["reason"], "SHOT_DATA_UNAVAILABLE")
            self.assertEqual(rejection["payload_shape"]["periods_type"], "NoneType")

if __name__ == "__main__":
    unittest.main()
