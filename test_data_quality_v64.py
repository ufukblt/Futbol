import unittest
from data_quality_v64 import validate_fixture, validate_observation

class V64DataQualityTests(unittest.TestCase):
    def test_fixture_requires_timezone_aware_kickoff(self):
        row={"league_id":"PL","season_id":"2627","home_team_id":"A","away_team_id":"B","match_status":"SCHEDULED","kickoff_utc":"2026-12-20T15:00:00"}
        result=validate_fixture(row)
        self.assertFalse(result["valid"])
        self.assertIn("INVALID_OR_NAIVE_KICKOFF",result["errors"])

    def test_same_team_fixture_rejected(self):
        row={"league_id":"PL","season_id":"2627","home_team_id":"A","away_team_id":"A","match_status":"SCHEDULED","kickoff_utc":"2026-12-20T15:00:00Z"}
        self.assertIn("SAME_HOME_AWAY_TEAM",validate_fixture(row)["errors"])

    def test_post_cutoff_capture_is_rejected(self):
        row={"source_id":"S","source_record_id":"R","snapshot_id":"P","captured_at_utc":"2026-12-20T15:01:00Z","event_at_utc":"2026-12-20T14:00:00Z","data_status":"VERIFIED","license_status":"OPEN","validation_status":"PASS"}
        result=validate_observation(row,"2026-12-20T15:00:00Z","2026-12-20T16:00:00Z")
        self.assertIn("CAPTURE_AFTER_PREDICTION_CUTOFF",result["errors"])

    def test_post_cutoff_event_is_rejected(self):
        row={"source_id":"S","source_record_id":"R","snapshot_id":"P","captured_at_utc":"2026-12-20T14:30:00Z","event_at_utc":"2026-12-20T15:01:00Z","data_status":"VERIFIED","license_status":"OPEN","validation_status":"PASS"}
        result=validate_observation(row,"2026-12-20T15:00:00Z","2026-12-20T16:00:00Z")
        self.assertIn("EVENT_AFTER_PREDICTION_CUTOFF",result["errors"])

    def test_missing_value_is_not_imputed(self):
        row={"source_id":"S","source_record_id":"R","snapshot_id":"P","captured_at_utc":"2026-12-20T14:30:00Z","event_at_utc":None,"data_status":"MISSING","license_status":"OPEN","validation_status":"PASS","numeric_value":None}
        result=validate_observation(row,"2026-12-20T15:00:00Z","2026-12-20T16:00:00Z")
        self.assertTrue(result["record_valid"])
        self.assertFalse(result["model_eligible"])

    def test_negative_numeric_value_is_rejected(self):
        row={"source_id":"S","source_record_id":"R","snapshot_id":"P","captured_at_utc":"2026-12-20T14:30:00Z","event_at_utc":None,"data_status":"VERIFIED","license_status":"OPEN","validation_status":"PASS","numeric_value":-0.1}
        self.assertIn("NEGATIVE_NUMERIC_VALUE",validate_observation(row)["errors"])

    def test_prediction_cutoff_must_be_before_kickoff(self):
        row={"source_id":"S","source_record_id":"R","snapshot_id":"P","captured_at_utc":"2026-12-20T14:30:00Z","data_status":"VERIFIED","license_status":"OPEN","validation_status":"PASS"}
        result=validate_observation(row,"2026-12-20T16:00:00Z","2026-12-20T16:00:00Z")
        self.assertIn("PREDICTION_CUTOFF_NOT_PRE_KICKOFF",result["errors"])

if __name__ == "__main__":
    unittest.main()
