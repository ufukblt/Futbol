import unittest
from canonical_match_id import canonical_match_id, canonical_match_payload

class CanonicalMatchIdTests(unittest.TestCase):
    def test_equivalent_offsets_produce_same_utc_identity(self):
        a = canonical_match_id("PL", "2026/27", "2026-12-20T15:00:00Z", "arsenal", "chelsea")
        b = canonical_match_id("PL", "2026/27", "2026-12-20T18:00:00+03:00", "arsenal", "chelsea")
        self.assertEqual(a, b)

    def test_home_away_direction_is_part_of_identity(self):
        a = canonical_match_id("PL", "2026/27", "2026-12-20T15:00:00Z", "arsenal", "chelsea")
        b = canonical_match_id("PL", "2026/27", "2026-12-20T15:00:00Z", "chelsea", "arsenal")
        self.assertNotEqual(a, b)

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "explicit UTC offset"):
            canonical_match_id("PL", "2026/27", "2026-12-20T15:00:00", "arsenal", "chelsea")

    def test_same_team_is_rejected(self):
        with self.assertRaises(ValueError):
            canonical_match_id("PL", "2026/27", "2026-12-20T15:00:00Z", "arsenal", "arsenal")

    def test_canonical_payload_normalizes_to_utc(self):
        payload = canonical_match_payload("PL", "2026/27", "2026-12-20T18:00:00+03:00", "Arsenal", "Chelsea")
        self.assertEqual(payload["kickoff_utc"], "2026-12-20T15:00:00Z")

if __name__ == "__main__":
    unittest.main()
