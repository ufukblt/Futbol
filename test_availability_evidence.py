import tempfile, unittest
from pathlib import Path
from availability_evidence import validate_record, validate_file

BASE={"league":"Premier League","team":"Arsenal","subject":"Player A","evidence_type":"injury",
 "status":"confirmed_out","source_type":"official_club","source_url":"https://club.example/news",
 "published_at_utc":"2026-12-12T10:00:00Z","captured_at_utc":"2026-12-12T10:30:00Z",
 "valid_for_kickoff_utc":"2026-12-13T15:00:00Z","notes":"Official club statement"}

class AvailabilityEvidenceTests(unittest.TestCase):
    def test_accepts_timestamped_official_source(self):
        row=validate_record(BASE)
        self.assertEqual(row["status"],"confirmed_out")
        self.assertEqual(len(row["evidence_id"]),64)
        self.assertFalse(row.get("model_ingestion_enabled",False))
    def test_rejects_inferred_absence_without_source(self):
        row=dict(BASE); row["source_url"]=""
        with self.assertRaises(ValueError): validate_record(row)
    def test_rejects_published_after_capture(self):
        row=dict(BASE); row["published_at_utc"]="2026-12-12T11:00:00Z"
        with self.assertRaisesRegex(ValueError,"published_at_utc"): validate_record(row)
    def test_rejects_evidence_captured_after_kickoff(self):
        row=dict(BASE); row["captured_at_utc"]="2026-12-13T16:00:00Z"
        with self.assertRaisesRegex(ValueError,"after kickoff"): validate_record(row)
    def test_lineup_status_is_distinct_from_prediction(self):
        row=dict(BASE); row.update(evidence_type="lineup",status="predicted_starter")
        self.assertEqual(validate_record(row)["status"],"predicted_starter")
        row["status"]="confirmed_starter"
        self.assertEqual(validate_record(row)["status"],"confirmed_starter")
    def test_file_reports_invalid_rows_without_promoting(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"evidence.jsonl"; out=Path(td)/"out.json"
            import json
            src.write_text(json.dumps(BASE)+"\n"+json.dumps({**BASE,"source_url":""}),encoding="utf-8")
            report=validate_file(src,out)
            self.assertEqual(report["records_valid"],1)
            self.assertEqual(report["records_rejected"],1)
            self.assertFalse(report["model_ingestion_enabled"])

if __name__=="__main__": unittest.main()
