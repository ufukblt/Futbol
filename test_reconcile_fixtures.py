import unittest
from reconcile_fixtures import team_key, norm, DAYS_AHEAD

class FixtureAliasTests(unittest.TestCase):
    def test_premier_league_abbreviations_are_explicit(self):
        self.assertEqual(team_key("Premier League","Man City"),norm("Manchester City"))
        self.assertEqual(team_key("Premier League","Nott'm Forest"),norm("Nottingham Forest"))

    def test_league_scoped_aliases_do_not_leak(self):
        self.assertEqual(team_key("La Liga","Sevilla FC"),norm("Sevilla"))
        self.assertEqual(team_key("Serie A","Roma"),norm("AS Roma"))
        self.assertNotEqual(team_key("Premier League","Roma"),norm("AS Roma"))

    def test_reconciliation_horizon_matches_60_day_scoreboard(self):
        self.assertEqual(DAYS_AHEAD, 60)

    def test_unknown_names_are_not_fuzzy_matched(self):
        self.assertEqual(team_key("Premier League","Unknown FC"),norm("Unknown FC"))

if __name__=="__main__":
    unittest.main()
