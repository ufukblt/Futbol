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

    def test_valencia_malaga_superseded_open_matchday_record_is_quarantined(self):
        from reconcile_fixtures import stale_fixture_override
        override = stale_fixture_override("La Liga", "2027-01-09", "Valencia CF", "Málaga CF")
        self.assertIsNotNone(override)
        self.assertEqual(override["status"], "STALE_SOURCE_SUPERSEDED")
        self.assertEqual(override["official_date"], "2027-01-10")
        self.assertEqual(override["official_time_local"], "15:15")

    def test_psg_marseille_stale_open_matchday_date_is_quarantined(self):
        from reconcile_fixtures import stale_fixture_override
        override = stale_fixture_override("Ligue 1", "2027-02-05", "Paris Saint-Germain", "Olympique de Marseille")
        self.assertIsNotNone(override)
        self.assertEqual(override["status"], "STALE_SOURCE_SUPERSEDED")
        self.assertEqual(override["official_date"], "2027-02-07")
        self.assertEqual(override["official_time_local"], "20:45")

    def test_stale_fixture_override_is_exact_and_does_not_expand(self):
        from reconcile_fixtures import stale_fixture_override
        self.assertIsNone(stale_fixture_override("La Liga", "2027-01-10", "Valencia CF", "Málaga CF"))
        self.assertIsNone(stale_fixture_override("La Liga", "2027-01-09", "Valencia CF", "Sevilla FC"))
        self.assertIsNone(stale_fixture_override("Premier League", "2027-01-09", "Valencia CF", "Málaga CF"))

    def test_unknown_names_are_not_fuzzy_matched(self):
        self.assertEqual(team_key("Premier League","Unknown FC"),norm("Unknown FC"))

if __name__=="__main__":
    unittest.main()
