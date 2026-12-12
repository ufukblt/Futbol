import unittest
from openfootball_reconciliation import canonical_team, load_registry


class V64AliasRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def test_all_five_leagues_have_open_matchday_and_espn_crosswalks(self):
        expected = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}
        aliases = self.registry["aliases"]
        self.assertEqual(set(aliases), expected)
        for league in expected:
            self.assertTrue(aliases[league].get("Open-Matchday"))
            self.assertTrue(aliases[league].get("ESPN"))

    def test_named_aliases_are_source_scoped(self):
        self.assertEqual(canonical_team("Premier League", "Open-Matchday", "Man Utd", self.registry), "manchesterunited")
        self.assertEqual(canonical_team("Premier League", "ESPN", "Manchester United", self.registry), "manchesterunited")
        self.assertEqual(canonical_team("Premier League", "UnknownProvider", "Manchester United FC", self.registry), "manchesterunitedfc")

    def test_aliases_do_not_leak_between_leagues(self):
        self.assertEqual(canonical_team("La Liga", "Open-Matchday", "Celta", self.registry), "celtavigo")
        self.assertNotEqual(canonical_team("Serie A", "Open-Matchday", "Celta", self.registry), "celtavigo")


    def test_open_matchday_and_espn_alias_inventory_has_consistent_canonical_ids(self):
        for league, sources in self.registry["aliases"].items():
            om_ids = {value for value in sources["Open-Matchday"].values()}
            espn_ids = {value for value in sources["ESPN"].values()}
            self.assertEqual(om_ids, espn_ids, league)
            if "OpenFootball" in sources:
                self.assertTrue(set(sources["OpenFootball"].values()).issubset(om_ids), league)

    def test_openfootball_scope_is_not_claimed_complete(self):
        aliases = self.registry["aliases"]
        self.assertEqual(len(aliases["Premier League"].get("OpenFootball", {})), 8)
        for league in ("La Liga", "Bundesliga", "Serie A", "Ligue 1"):
            self.assertNotIn("OpenFootball", aliases[league])


if __name__ == "__main__":
    unittest.main()
