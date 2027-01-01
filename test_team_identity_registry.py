import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from team_identity_registry import RegistryError, TeamIdentityRegistry

LEAGUES = [
    {"league_id":"league:eng:premier-league","canonical_name":"Premier League","country_code":"ENG","competition_code":"PL"},
    {"league_id":"league:esp:la-liga","canonical_name":"La Liga","country_code":"ESP","competition_code":"LL"},
    {"league_id":"league:deu:bundesliga","canonical_name":"Bundesliga","country_code":"DEU","competition_code":"BL"},
    {"league_id":"league:ita:serie-a","canonical_name":"Serie A","country_code":"ITA","competition_code":"SA"},
    {"league_id":"league:fra:ligue-1","canonical_name":"Ligue 1","country_code":"FRA","competition_code":"L1"},
]
TEAM_FIELDS = ["team_id","canonical_name","country_code","status","evidence_url","observed_at_utc"]
ALIAS_FIELDS = ["league_id","source_id","alias","source_team_id","team_id","valid_from","valid_to","status","evidence_url","observed_at_utc"]
MEMBERSHIP_FIELDS = ["team_id","league_id","season","valid_from","valid_to","status","evidence_url","observed_at_utc"]


class TeamIdentityRegistryTests(unittest.TestCase):
    def build(self, root, teams=None, aliases=None, memberships=None):
        def write(name, fields, rows):
            with (root / name).open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
        write("league_registry.csv", ["league_id","canonical_name","country_code","competition_code"], LEAGUES)
        write("team_registry.csv", TEAM_FIELDS, teams or [])
        write("team_aliases.csv", ALIAS_FIELDS, aliases or [])
        write("team_membership.csv", MEMBERSHIP_FIELDS, memberships or [])
        return TeamIdentityRegistry(root)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.team = {"team_id":"team:eng:arsenal","canonical_name":"Arsenal FC","country_code":"ENG","status":"VERIFIED","evidence_url":"https://example.org/official","observed_at_utc":"2026-12-01T10:00:00Z"}
        self.membership = {"team_id":"team:eng:arsenal","league_id":LEAGUES[0]["league_id"],"season":"2026/27","valid_from":"2026-07-01","valid_to":"","status":"VERIFIED","evidence_url":"https://example.org/official","observed_at_utc":"2026-12-01T10:00:00Z"}
        self.alias = {"league_id":LEAGUES[0]["league_id"],"source_id":"fixture-source-a","alias":"Arsenal","source_team_id":"","team_id":"team:eng:arsenal","valid_from":"2026-07-01","valid_to":"","status":"VERIFIED","evidence_url":"https://example.org/official","observed_at_utc":"2026-12-01T10:00:00Z"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_sha256_manifest_matches_all_identity_ledgers(self):
        repo_root = Path(__file__).parent
        manifest = repo_root / "data" / "team_identity" / "SHA256SUMS.txt"
        for line in manifest.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("SHA-256"):
                continue
            expected, relative_path = line.split("  ", 1)
            actual = hashlib.sha256((repo_root / relative_path).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, relative_path)

    def test_five_league_ids_are_independent_of_team_ids(self):
        registry = self.build(self.root, [self.team])
        self.assertEqual(len(registry.leagues), 5)
        self.assertNotIn("league:eng:premier-league", self.team["team_id"])

    def test_exact_alias_resolves_only_within_league_and_source(self):
        registry = self.build(self.root, [self.team], [self.alias], [self.membership])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal", "2026/27", "2026-07-20").team_id, "team:eng:arsenal")
        self.assertEqual(registry.resolve(LEAGUES[1]["league_id"], "fixture-source-a", "Arsenal", "2026/27", "2026-07-20").status, "UNVERIFIED")
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "other-source", "Arsenal", "2026/27", "2026-07-20").status, "UNVERIFIED")

    def test_duplicate_team_ids_fail_closed(self):
        with self.assertRaisesRegex(RegistryError, "DUPLICATE_TEAM_ID"):
            self.build(self.root, [self.team, dict(self.team)])

    def test_same_alias_to_different_teams_is_ambiguous(self):
        second = dict(self.team, team_id="team:eng:arsenal-women", canonical_name="Arsenal Women")
        alias2 = dict(self.alias, team_id="team:eng:arsenal-women")
        registry = self.build(self.root, [self.team, second], [self.alias, alias2])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal").reason, "AMBIGUOUS_ALIAS")

    def test_duplicate_alias_record_fails_closed(self):
        with self.assertRaisesRegex(RegistryError, "DUPLICATE_ALIAS_RECORD"):
            self.build(self.root, [self.team], [self.alias, dict(self.alias)])

    def test_unverified_alias_never_resolves(self):
        alias = dict(self.alias, status="UNVERIFIED")
        registry = self.build(self.root, [self.team], [alias])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal").reason, "ALIAS_NOT_VERIFIED")

    def test_fixture_home_away_same_team_is_rejected(self):
        registry = self.build(self.root, [self.team], [self.alias], [self.membership])
        _, _, status = registry.resolve_fixture(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal", "Arsenal", "2026/27", "2026-07-20")
        self.assertEqual(status, "UNVERIFIED")

    def test_missing_season_membership_is_unverified(self):
        registry = self.build(self.root, [self.team], [self.alias])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal", "2026/27").reason, "SEASON_MEMBERSHIP_NOT_UNIQUELY_VERIFIED")

    def test_unregistered_alias_is_not_fuzzy_matched(self):
        registry = self.build(self.root, [self.team], [self.alias])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenall").reason, "ALIAS_NOT_REGISTERED")

    def test_alias_validity_window_is_enforced(self):
        registry = self.build(self.root, [self.team], [self.alias], [self.membership])
        self.assertEqual(registry.resolve(LEAGUES[0]["league_id"], "fixture-source-a", "Arsenal", "2026/27", "2025-06-30").reason, "ALIAS_OUTSIDE_VALIDITY")

    def test_team_id_survives_multiple_season_memberships(self):
        second_membership = dict(self.membership, season="2025/26", valid_from="2025-07-01", valid_to="2026-06-30")
        registry = self.build(self.root, [self.team], [self.alias], [self.membership, second_membership])
        self.assertEqual({m["team_id"] for m in registry.memberships}, {"team:eng:arsenal"})
        self.assertEqual(len({m["season"] for m in registry.memberships}), 2)

    def test_naive_observation_timestamp_is_rejected(self):
        team = dict(self.team, observed_at_utc="2026-12-01T10:00:00")
        with self.assertRaisesRegex(RegistryError, "NAIVE_OBSERVED_AT"):
            self.build(self.root, [team])

    def test_verified_2024_25_to_2026_27_memberships_cover_all_five_leagues(self):
        data_dir = Path(__file__).parent / "data" / "team_identity"
        registry = TeamIdentityRegistry(data_dir)
        counts = {}
        for row in registry.memberships:
            key = (row["season"], row["league_id"])
            counts[key] = counts.get(key, 0) + 1
        self.assertEqual(len(registry.teams), 121)
        self.assertEqual(len(registry.aliases), 342)
        self.assertEqual(len(registry.memberships), 288)
        expected = {
            "league:eng:premier-league": 20,
            "league:esp:la-liga": 20,
            "league:deu:bundesliga": 18,
            "league:ita:serie-a": 20,
            "league:fra:ligue-1": 18,
        }
        for league_id, count in expected.items():
            self.assertEqual(counts[("2024/25", league_id)], count)
            self.assertEqual(counts[("2025/26", league_id)], count)
            self.assertEqual(counts[("2026/27", league_id)], count)
        self.assertTrue(all(row["team_id"].startswith("team:") for row in registry.teams))
        self.assertFalse(any(row["league_id"] in row["team_id"] for row in registry.memberships))
        for season in ("2024/25", "2025/26", "2026/27"):
            self.assertEqual(len({row["team_id"] for row in registry.memberships if row["season"] == season}), 96)

    def test_duplicate_membership_for_same_team_season_fails_closed(self):
        second = dict(self.membership)
        with self.assertRaisesRegex(RegistryError, "DUPLICATE_MEMBERSHIP_RECORD"):
            self.build(self.root, [self.team], [self.alias], [self.membership, second])

    def test_duplicate_provider_team_ids_fail_closed(self):
        first = dict(self.alias, source_team_id="provider-42")
        second = dict(self.alias, alias="Arsenal alternate", source_team_id="provider-42")
        with self.assertRaisesRegex(RegistryError, "DUPLICATE_PROVIDER_TEAM_ID"):
            self.build(self.root, [self.team], [first, second], [self.membership])

    def test_openligadb_provider_team_id_resolves_exactly(self):
        data_dir = Path(__file__).parent / "data" / "team_identity"
        registry = TeamIdentityRegistry(data_dir)
        result = registry.resolve_provider_id(
            "league:deu:bundesliga",
            "openligadb_bundesliga_results",
            "199",
            "2025/26",
            "2025-08-15",
        )
        self.assertEqual(result.status, "VERIFIED")
        self.assertEqual(result.team_id, "team:DEU:fc-heidenheim-1846")
        historical = registry.resolve_provider_id(
            "league:deu:bundesliga",
            "openligadb_bundesliga_results",
            "104",
            "2024/25",
            "2024-08-15",
        )
        self.assertEqual(historical.status, "VERIFIED")
        self.assertEqual(historical.team_id, "team:DEU:holstein-kiel")
        expired = registry.resolve_provider_id(
            "league:deu:bundesliga",
            "openligadb_bundesliga_results",
            "199",
            "2026/27",
            "2026-08-15",
        )
        self.assertEqual(expired.status, "UNVERIFIED")

    def test_openfootball_2025_26_aliases_are_exact_and_source_scoped(self):
        data_dir = Path(__file__).parent / "data" / "team_identity"
        registry = TeamIdentityRegistry(data_dir)
        result = registry.resolve(
            "league:eng:premier-league",
            "openfootball_scores",
            "Bournemouth",
            "2025/26",
            "2025-08-15",
        )
        self.assertEqual(result.team_id, "team:ENG:afc-bournemouth")
        self.assertEqual(result.status, "VERIFIED")
        wrong_source = registry.resolve(
            "league:eng:premier-league",
            "espn",
            "Bournemouth",
            "2025/26",
            "2025-08-15",
        )
        self.assertEqual(wrong_source.status, "UNVERIFIED")

    def test_2024_25_bournemouth_membership_is_verified_but_openfootballbase_alias_is_missing(self):
        data_dir = Path(__file__).parent / "data" / "team_identity"
        registry = TeamIdentityRegistry(data_dir)
        memberships = [
            row for row in registry.memberships
            if row["team_id"] == "team:ENG:afc-bournemouth"
            and row["league_id"] == "league:eng:premier-league"
            and row["season"] == "2024/25"
        ]
        self.assertEqual(len(memberships), 1)
        result = registry.resolve(
            "league:eng:premier-league",
            "openfootballbase_data",
            "AFC Bournemouth F.C.",
            "2024/25",
            "2024-08-17",
        )
        self.assertEqual(result.status, "UNVERIFIED")

    def test_official_2024_25_aliases_resolve_with_season_scope(self):
        data_dir = Path(__file__).parent / "data" / "team_identity"
        registry = TeamIdentityRegistry(data_dir)
        result = registry.resolve(
            "league:eng:premier-league",
            "official:premierleague_2024_25",
            "Bournemouth",
            "2024/25",
            "2024-08-17",
        )
        self.assertEqual(result.team_id, "team:ENG:afc-bournemouth")
        self.assertEqual(result.status, "VERIFIED")
        expired = registry.resolve(
            "league:eng:premier-league",
            "official:premierleague_2024_25",
            "Bournemouth",
            "2025/26",
            "2025-08-17",
        )
        self.assertEqual(expired.status, "UNVERIFIED")

    def test_same_source_alias_in_two_leagues_is_separately_scoped(self):
        team_eng = dict(self.team, team_id="team:eng:united", canonical_name="United FC")
        team_esp = dict(self.team, team_id="team:esp:united", country_code="ESP", canonical_name="United FC")
        alias_eng = dict(self.alias, alias="United", team_id="team:eng:united")
        alias_esp = dict(self.alias, alias="United", team_id="team:esp:united", league_id="league:esp:la-liga")
        registry = self.build(self.root, [team_eng, team_esp], [alias_eng, alias_esp])
        self.assertEqual(registry.resolve("league:eng:premier-league", "fixture-source-a", "United").team_id, "team:eng:united")
        self.assertEqual(registry.resolve("league:esp:la-liga", "fixture-source-a", "United").team_id, "team:esp:united")


if __name__ == "__main__":
    unittest.main()
