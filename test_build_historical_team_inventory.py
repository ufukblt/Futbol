import unittest
from build_historical_team_inventory import build_inventory

class HistoricalTeamInventoryTests(unittest.TestCase):
    def test_exact_league_scoped_alias_resolves_identity_but_not_historical_membership(self):
        results = [
            {"league":"Bundesliga","season":"2025-26","home":"Bayern Munich","away":"FC Cologne"},
            {"league":"Bundesliga","season":"2025-26","home":"Bayern Munich","away":"FC Cologne"},
        ]
        aliases = [
            {"league_code":"BL","alias":"Bayern Munich","team_id":"tm_bayern","status":"VERIFIED"},
            {"league_code":"BL","alias":"FC Cologne","team_id":"tm_koln","status":"VERIFIED"},
        ]
        rows = build_inventory(results, aliases)
        self.assertEqual(len(rows), 2)
        bayern = next(r for r in rows if r["source_team_name"] == "Bayern Munich")
        self.assertEqual(bayern["canonical_team_id"], "")
        self.assertEqual(bayern["candidate_team_id"], "tm_bayern")
        self.assertEqual(bayern["candidate_identity_status"], "UNIQUE_ALIAS_CANDIDATE")
        self.assertEqual(bayern["identity_status"], "UNVERIFIED")
        self.assertEqual(bayern["membership_status"], "UNVERIFIED")
        self.assertEqual(bayern["home_appearances"], "2")

    def test_ambiguous_alias_fails_closed(self):
        results = [{"league":"Premier League","season":"2025-26","home":"United","away":"Arsenal"}]
        aliases = [
            {"league_code":"PL","alias":"United","team_id":"tm_manchester","status":"VERIFIED"},
            {"league_code":"PL","alias":"United","team_id":"tm_sheffield","status":"VERIFIED"},
            {"league_code":"PL","alias":"Arsenal","team_id":"tm_arsenal","status":"VERIFIED"},
        ]
        rows = build_inventory(results, aliases)
        united = next(r for r in rows if r["source_team_name"] == "United")
        self.assertEqual(united["identity_status"], "UNVERIFIED")
        self.assertEqual(united["candidate_identity_status"], "AMBIGUOUS_ALIAS")
        self.assertEqual(united["candidate_team_id"], "")

    def test_unknown_team_is_preserved_not_dropped_or_zero_filled(self):
        results = [{"league":"Serie A","season":"2014-15","home":"Historical Club","away":"Juventus"}]
        rows = build_inventory(results, [])
        unknown = next(r for r in rows if r["source_team_name"] == "Historical Club")
        self.assertEqual(unknown["identity_status"], "UNVERIFIED")
        self.assertEqual(unknown["candidate_identity_status"], "NO_ALIAS")
        self.assertEqual(unknown["membership_status"], "UNVERIFIED")
        self.assertEqual(unknown["total_appearances"], "1")

    def test_missing_team_or_unknown_league_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "missing away team"):
            build_inventory([{"league":"La Liga","season":"2024-25","home":"Club A","away":""}], [])
        with self.assertRaisesRegex(ValueError, "unsupported or missing league"):
            build_inventory([{"league":"Other","season":"2024-25","home":"A","away":"B"}], [])

if __name__ == "__main__":
    unittest.main()
