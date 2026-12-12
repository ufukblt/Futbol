import unittest
from datetime import datetime, timezone
from openfootball_reconciliation import reconcile_records, canonical_team, load_registry, open_matchday_snapshot_status, validate_alias_registry

REGISTRY = {
    "schema": "team-alias-registry-v1",
    "aliases": {
        "Premier League": {
            "OpenFootball": {"Manchester United FC": "manutd", "Arsenal FC": "arsenal"},
            "Open-Matchday": {"Man Utd": "manutd", "Arsenal": "arsenal"}
        }
    }
}


def manifest(freshness="FRESH"):
    return {
        "records": [{"league": "Premier League", "freshness_status": freshness,
                     "model_use_eligible": freshness == "FRESH"}],
        "matches": [{"league": "Premier League", "date": "2026-12-20",
                     "home": "Manchester United FC", "away": "Arsenal FC",
                     "home_goals": 2, "away_goals": 1}]
    }


class OpenFootballReconciliationTests(unittest.TestCase):
    def test_source_specific_aliases_resolve_same_club(self):
        self.assertEqual(canonical_team("Premier League", "OpenFootball",
                                        "Manchester United FC", REGISTRY), "manutd")
        self.assertEqual(canonical_team("Premier League", "Open-Matchday",
                                        "Man Utd", REGISTRY), "manutd")

    def test_all_premier_league_sources_share_canonical_team_ids(self):
        pairs = [
            ("Coventry City FC", "Coventry", "coventrycity"),
            ("Hull City AFC", "Hull", "hullcity"),
            ("Ipswich Town FC", "Ipswich", "ipswichtown"),
            ("Manchester United FC", "Man Utd", "manchesterunited"),
            ("Leeds United FC", "Leeds", "leedsunited"),
        ]
        registry = load_registry()
        for openfootball_name, open_matchday_name, expected in pairs:
            self.assertEqual(canonical_team("Premier League", "OpenFootball", openfootball_name, registry), expected)
            self.assertEqual(canonical_team("Premier League", "Open-Matchday", open_matchday_name, registry), expected)

    def test_alias_registry_rejects_normalized_collision(self):
        bad = {
            "schema": "team-alias-registry-v1",
            "aliases": {"Premier League": {"Open-Matchday": {"Man Utd": "manutd", "man utd": "otherteam"}}}
        }
        with self.assertRaisesRegex(ValueError, "normalized alias collision"):
            validate_alias_registry(bad)

    def test_exact_score_match_is_verified(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal",
               "home_goals": 2, "away_goals": 1}]
        result = reconcile_records(manifest(), om, REGISTRY)
        self.assertEqual(result["counts"], {"MATCHED_SCORE": 1})

    def test_score_conflict_is_not_silently_overwritten(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal",
               "home_goals": 1, "away_goals": 1}]
        result = reconcile_records(manifest(), om, REGISTRY)
        self.assertEqual(result["counts"], {"SCORE_CONFLICT": 1})

    def test_stale_source_never_verifies_a_match(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal",
               "home_goals": 2, "away_goals": 1}]
        result = reconcile_records(manifest("STALE"), om, REGISTRY)
        self.assertEqual(result["counts"], {"SOURCE_OPENFOOTBALL_STALE": 1})

    def test_duplicate_candidates_are_ambiguous(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal", "home_goals": 2, "away_goals": 1},
              {"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal", "home_goals": 2, "away_goals": 1}]
        result = reconcile_records(manifest(), om, REGISTRY)
        self.assertEqual(result["counts"], {"AMBIGUOUS": 1})

    def test_stale_open_matchday_snapshot_blocks_verification(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Man Utd", "away": "Arsenal",
               "home_goals": 2, "away_goals": 1}]
        result = reconcile_records(manifest(), om, REGISTRY,
                                   open_matchday_status="STALE")
        self.assertEqual(result["counts"], {"SOURCE_OPEN_MATCHDAY_STALE": 1})

    def test_open_matchday_snapshot_requires_timezone(self):
        self.assertEqual(open_matchday_snapshot_status(
            {"created_at_utc": "2026-12-13T10:00:00"},
            now=datetime(2026, 12, 13, 11, tzinfo=timezone.utc)), "UNKNOWN")

    def test_open_matchday_recent_aware_snapshot_is_fresh(self):
        self.assertEqual(open_matchday_snapshot_status(
            {"created_at_utc": "2026-12-13T10:00:00Z"},
            now=datetime(2026, 12, 13, 11, tzinfo=timezone.utc)), "FRESH")

    def test_open_matchday_future_snapshot_is_rejected(self):
        self.assertEqual(open_matchday_snapshot_status(
            {"created_at_utc": "2026-12-13T12:00:00Z"},
            now=datetime(2026, 12, 13, 11, tzinfo=timezone.utc)), "FUTURE")

    def test_open_matchday_snapshot_age_is_checked(self):
        self.assertEqual(open_matchday_snapshot_status(
            {"created_at_utc": "2026-12-01T10:00:00Z"},
            now=datetime(2026, 12, 13, 11, tzinfo=timezone.utc)), "STALE")

    def test_unknown_names_are_not_fuzzy_matched(self):
        om = [{"league": "Premier League", "date": "2026-12-20",
               "home": "Manchester Utd", "away": "Arsenal",
               "home_goals": 2, "away_goals": 1}]
        result = reconcile_records(manifest(), om, REGISTRY)
        self.assertEqual(result["counts"], {"UNMATCHED": 1})


if __name__ == "__main__":
    unittest.main()
