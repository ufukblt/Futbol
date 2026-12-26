import unittest
from pathlib import Path
from canonical_team_registry import (
    VERIFIED, UNVERIFIED, canonical_team_id, normalize_alias, read_csv,
    resolve_team, validate_registry,
)

class CanonicalTeamRegistryTests(unittest.TestCase):
    def setUp(self):
        self.arsenal_id = canonical_team_id("GB", "arsenal-fc")
        self.teams = [{"team_id": self.arsenal_id, "country_code": "GB",
                       "canonical_key": "arsenal-fc", "canonical_name": "Arsenal",
                       "status": VERIFIED}]
        self.aliases = [{"provider": "provider-a", "league_code": "PL",
                         "provider_team_id": "101", "alias": "Arsenal FC",
                         "team_id": self.arsenal_id, "status": VERIFIED}]
        self.memberships = [{"team_id": self.arsenal_id, "competition_id": "PL",
                             "season": "2026", "status": VERIFIED}]

    def resolve(self, **overrides):
        args = {"provider": "provider-a", "league_code": "PL", "season": "2026",
                "competition_id": "PL", "provider_team_id": "101",
                "teams": self.teams, "aliases": self.aliases,
                "memberships": self.memberships}
        args.update(overrides)
        return resolve_team(**args)

    def test_id_is_stable_and_independent_of_league(self):
        self.assertEqual(self.arsenal_id, canonical_team_id("GB", "arsenal-fc"))
        self.assertNotEqual(self.arsenal_id, canonical_team_id("ES", "arsenal-fc"))

    def test_normalization_handles_accents_without_fuzzy_matching(self):
        self.assertEqual(normalize_alias("1. FC Köln"), "1 fc koln")
        self.assertNotEqual(normalize_alias("FC Cologne"), normalize_alias("1. FC Köln"))

    def test_exact_provider_id_and_verified_membership_resolve(self):
        result = self.resolve()
        self.assertEqual(result["status"], VERIFIED)
        self.assertEqual(result["team_id"], self.arsenal_id)

    def test_no_fuzzy_or_unlisted_alias_fallback(self):
        result = self.resolve(provider_team_id="", alias="Arsenal Football Club")
        self.assertEqual(result["status"], UNVERIFIED)
        self.assertEqual(result["reason"], "NO_EXACT_ALIAS")

    def test_missing_season_membership_fails_closed(self):
        result = self.resolve(season="2025")
        self.assertEqual(result["status"], UNVERIFIED)
        self.assertEqual(result["reason"], "SEASON_MEMBERSHIP_NOT_VERIFIED")

    def test_unverified_alias_does_not_resolve(self):
        self.aliases[0]["status"] = UNVERIFIED
        result = self.resolve()
        self.assertEqual(result["status"], UNVERIFIED)
        self.assertEqual(result["reason"], "ALIAS_NOT_VERIFIED")

    def test_league_scoped_alias_wins_over_global_alias(self):
        other_id = canonical_team_id("GB", "arsenal-women")
        self.teams.append({"team_id": other_id, "country_code": "GB",
                           "canonical_key": "arsenal-women", "canonical_name": "Arsenal Women",
                           "status": VERIFIED})
        self.aliases.append({"provider": "provider-a", "league_code": "",
                             "provider_team_id": "101", "alias": "Arsenal FC",
                             "team_id": other_id, "status": VERIFIED})
        self.memberships.append({"team_id": other_id, "competition_id": "PLW",
                                 "season": "2026", "status": VERIFIED})
        self.assertEqual(self.resolve()["team_id"], self.arsenal_id)

    def test_duplicate_provider_identity_mapped_to_two_teams_is_rejected(self):
        other_id = canonical_team_id("GB", "arsenal-women")
        self.teams.append({"team_id": other_id, "country_code": "GB",
                           "canonical_key": "arsenal-women", "canonical_name": "Arsenal Women",
                           "status": VERIFIED})
        self.aliases.append({"provider": "provider-a", "league_code": "PL",
                             "provider_team_id": "101", "alias": "Arsenal",
                             "team_id": other_id, "status": VERIFIED})
        errors = validate_registry(self.teams, self.aliases, self.memberships)
        self.assertTrue(any("ambiguous alias/provider identity" in e for e in errors))

    def test_membership_is_competition_and_season_specific(self):
        result = self.resolve(competition_id="LL", league_code="LL")
        self.assertEqual(result["status"], UNVERIFIED)

    def test_canonical_key_change_changes_id_and_must_be_curated(self):
        self.assertNotEqual(self.arsenal_id, canonical_team_id("GB", "arsenal-football-club"))

    def test_official_2026_27_registry_has_all_five_leagues(self):
        root = Path(__file__).parent
        teams = read_csv(root / "data/team_registry/teams.csv")
        aliases = read_csv(root / "data/team_registry/team_aliases.csv")
        memberships = read_csv(root / "data/team_registry/team_season_memberships.csv")
        self.assertEqual(len(teams), 109)
        self.assertEqual(len(aliases), 196)
        self.assertEqual(len(memberships), 96)
        counts = {}
        for row in memberships:
            counts[row["league_code"]] = counts.get(row["league_code"], 0) + 1
            self.assertEqual(row["season"], "2026/27")
            self.assertEqual(row["status"], VERIFIED)
        self.assertEqual(counts, {"PL": 20, "LL": 20, "BL": 18, "SA": 20, "L1": 18})
        self.assertEqual(validate_registry(teams, aliases, memberships), [])
        historical_candidates = [t for t in teams if t["status"] == UNVERIFIED]
        self.assertEqual(len(historical_candidates), 13)
        historical_aliases = [a for a in aliases if a["provider"] == "openfootball-historical"]
        self.assertEqual(len(historical_aliases), 22)
        self.assertTrue(all(a["status"] == UNVERIFIED for a in historical_aliases))
        # All 78 exact names observed in the Form-v2 lock cohort resolve only
        # within their league and 2026/27 membership; no fuzzy alias matching.
        lock_aliases = [a for a in aliases if a["provider"] == "form-v2-lock-name-crosswalk"]
        self.assertEqual(len(lock_aliases), 78)
        for alias in lock_aliases:
            result = resolve_team(
                provider="form-v2-lock-name-crosswalk",
                league_code=alias["league_code"],
                season="2026/27",
                competition_id=alias["league_code"],
                alias=alias["alias"],
                teams=teams, aliases=aliases, memberships=memberships,
            )
            self.assertEqual(result["status"], VERIFIED, alias["alias"])
            self.assertEqual(result["team_id"], alias["team_id"])

if __name__ == "__main__":
    unittest.main()
