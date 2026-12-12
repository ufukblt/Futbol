import unittest
from openfootball_reconciliation import canonical_team, load_registry, validate_alias_registry, norm

EXPECTED_OPENFOOTBALL_ROSTER = {
    "Premier League": 20,
    "La Liga": 20,
    "Bundesliga": 18,
    "Serie A": 20,
    "Ligue 1": 18,
}

class V64AliasRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def test_all_five_leagues_have_all_three_source_maps(self):
        aliases = self.registry["aliases"]
        self.assertEqual(set(aliases), set(EXPECTED_OPENFOOTBALL_ROSTER))
        for league in EXPECTED_OPENFOOTBALL_ROSTER:
            self.assertTrue(aliases[league].get("OpenFootball"), league)
            self.assertTrue(aliases[league].get("Open-Matchday"), league)
            self.assertTrue(aliases[league].get("ESPN"), league)

    def test_openfootball_roster_counts_match_league_team_counts(self):
        for league, expected in EXPECTED_OPENFOOTBALL_ROSTER.items():
            actual = len(self.registry["aliases"][league]["OpenFootball"])
            self.assertEqual(actual, expected, league)

    def test_named_aliases_are_source_scoped(self):
        self.assertEqual(canonical_team("Premier League", "Open-Matchday", "Man Utd", self.registry), "manutd")
        self.assertEqual(canonical_team("Premier League", "ESPN", "Manchester United", self.registry), "manutd")
        self.assertEqual(canonical_team("Premier League", "OpenFootball", "Manchester United FC", self.registry), "manutd")
        self.assertEqual(canonical_team("Premier League", "UnknownProvider", "Manchester United FC", self.registry), "manchesterunitedfc")

    def test_aliases_do_not_leak_between_leagues(self):
        self.assertEqual(canonical_team("La Liga", "Open-Matchday", "Celta", self.registry), "celtavigo")
        self.assertNotEqual(canonical_team("Serie A", "Open-Matchday", "Celta", self.registry), "celtavigo")

    def test_open_matchday_and_espn_observed_alias_sets_are_consistent(self):
        for league, sources in self.registry["aliases"].items():
            om_ids = {value for value in sources["Open-Matchday"].values()}
            espn_ids = {value for value in sources["ESPN"].values()}
            self.assertEqual({value for value in sources["OpenFootball"].values()}, om_ids, league)
            self.assertTrue(espn_ids.issubset(om_ids), league)

    def test_ligue1_espn_roster_gaps_are_not_filled_by_guessing(self):
        espn = self.registry["aliases"]["Ligue 1"]["ESPN"]
        self.assertIn("AS Monaco", espn)
        self.assertNotIn("AJ Auxerre", espn)
        self.assertNotIn("Toulouse FC", espn)
        self.assertEqual(len({norm(x) for x in espn}), 16)

    def test_every_openfootball_team_maps_to_a_nonblank_canonical_id(self):
        for league, sources in self.registry["aliases"].items():
            for name, target in sources["OpenFootball"].items():
                self.assertTrue(name.strip(), league)
                self.assertTrue(target.strip(), league)
                self.assertEqual(canonical_team(league, "OpenFootball", name, self.registry), norm(target))

    def test_normalized_alias_collisions_are_rejected(self):
        bad = {
            "schema": "team-alias-registry-v1",
            "aliases": {"Premier League": {"Open-Matchday": {
                "Man Utd": "manutd", "man utd": "different-team"
            }}}
        }
        with self.assertRaisesRegex(ValueError, "normalized alias collision"):
            validate_alias_registry(bad)

if __name__ == "__main__":
    unittest.main()
