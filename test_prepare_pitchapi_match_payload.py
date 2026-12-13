import unittest
from prepare_pitchapi_match_payload import prepare_match_payload, MAX_MATCH_PAYLOAD_BYTES

SCHEMA = "pitchapi-match-team-xg-v1"

class PreparePitchAPIMatchPayloadTests(unittest.TestCase):
    def test_removes_shot_array_but_preserves_match_provenance(self):
        payload={
            "schema":SCHEMA,
            "source_window":{"from":"2026-10-14","to":"2026-12-13"},
            "matches":[{"match_id":"m1","home_xg":1.2,"away_xg":0.8}],
            "rejections":[{"match_id":"m2","reason":"SHOT_DATA_UNAVAILABLE"}],
            "shots":[{"match_id":"m1","expected_goals":0.2} for _ in range(12000)],
        }
        match_payload,shot_count,size=prepare_match_payload(payload)
        self.assertEqual(shot_count,12000)
        self.assertNotIn("shots",match_payload)
        self.assertEqual(match_payload["matches"],payload["matches"])
        self.assertEqual(match_payload["rejections"],payload["rejections"])
        self.assertEqual(match_payload["source_window"],payload["source_window"])
        self.assertLess(size,MAX_MATCH_PAYLOAD_BYTES)

    def test_rejects_empty_match_records(self):
        with self.assertRaisesRegex(ValueError,"no match records"):
            prepare_match_payload({"schema":SCHEMA,"matches":[],"shots":[]})

    def test_rejects_malformed_shot_array(self):
        with self.assertRaisesRegex(ValueError,"shots must be a list"):
            prepare_match_payload({"schema":SCHEMA,"matches":[{"match_id":"m1"}],"shots":{}})

    def test_rejects_oversized_match_only_payload(self):
        payload={"schema":SCHEMA,"matches":[{"match_id":"m1","text":"x"*1_600_000}],"shots":[]}
        with self.assertRaisesRegex(ValueError,"exceeds safe limit"):
            prepare_match_payload(payload)

    def test_rejects_wrong_normalized_schema(self):
        with self.assertRaisesRegex(ValueError,"unexpected normalized payload schema"):
            prepare_match_payload({"schema":"wrong","matches":[{"match_id":"m1"}],"shots":[]})

if __name__=="__main__":
    unittest.main()
