import unittest
from validate_lineup_injury_evidence import validate_rows

BASE={
 "league":"Bundesliga","season":"2026/27","kickoff_utc":"2026-12-27T18:30:00Z",
 "canonical_match_id":"match_abc","home_team_id":"tm_home","away_team_id":"tm_away",
 "team_id":"tm_home","player_id":"player_1","player_name":"Player One",
 "evidence_type":"LINEUP","evidence_status":"CONFIRMED_LINEUP",
 "source_name":"Official club","source_url":"https://club.example/match",
 "source_published_at_utc":"2026-12-27T16:00:00Z",
 "observed_at_utc":"2026-12-27T16:05:00Z","evidence_sha256":"a"*64,"notes":""
}

class LineupInjuryEvidenceTests(unittest.TestCase):
    def test_valid_confirmed_lineup_passes(self):
        self.assertEqual(validate_rows([BASE]),[])

    def test_predicted_lineup_is_distinct_from_confirmed(self):
        row={**BASE,"evidence_status":"PREDICTED_LINEUP"}
        self.assertEqual(validate_rows([row]),[])

    def test_injury_status_cannot_be_labelled_as_lineup(self):
        row={**BASE,"evidence_status":"CONFIRMED_INJURY"}
        self.assertIn("row 2: INJURY_STATUS_TYPE_MISMATCH",validate_rows([row]))

    def test_post_kickoff_evidence_is_rejected(self):
        row={**BASE,"observed_at_utc":"2026-12-27T18:31:00Z"}
        self.assertIn("row 2: EVIDENCE_NOT_PREMATCH",validate_rows([row]))

    def test_published_after_observed_is_rejected(self):
        row={**BASE,"source_published_at_utc":"2026-12-27T16:06:00Z"}
        self.assertIn("row 2: PUBLISHED_AFTER_OBSERVED",validate_rows([row]))

    def test_missing_evidence_is_not_filled_or_required_to_have_url(self):
        row={**BASE,"evidence_status":"UNKNOWN","source_url":"","evidence_sha256":"","canonical_match_id":"","team_id":"","player_id":"","observed_at_utc":"","source_published_at_utc":""}
        self.assertEqual(validate_rows([row]),[])

    def test_naive_timestamp_is_rejected(self):
        row={**BASE,"observed_at_utc":"2026-12-27T16:05:00"}
        with self.assertRaisesRegex(ValueError,"timezone is required"):
            validate_rows([row])

    def test_invalid_hash_is_rejected(self):
        row={**BASE,"evidence_sha256":"not-a-hash"}
        self.assertIn("row 2: EVIDENCE_SHA256_REQUIRED",validate_rows([row]))

if __name__=="__main__": unittest.main()
