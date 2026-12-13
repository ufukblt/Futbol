import unittest
from datetime import datetime, timezone
from reconcile_fixtures import team_key, norm, snapshot_status, parse_espn_kickoff, kickoff_delta_minutes, fixture_date_in_espn_window, within_reconciliation_horizon

class FixtureAliasTests(unittest.TestCase):
    def test_premier_league_abbreviations_are_explicit(self):
        self.assertEqual(team_key("Premier League","Man City"),norm("Manchester City"))
        self.assertEqual(team_key("Premier League","Nott'm Forest"),norm("Nottingham Forest"))

    def test_league_scoped_aliases_do_not_leak(self):
        self.assertEqual(team_key("La Liga","Sevilla FC"),norm("Sevilla"))
        self.assertEqual(team_key("Serie A","Roma"),norm("AS Roma"))
        self.assertNotEqual(team_key("Premier League","Roma"),norm("AS Roma"))

    def test_unknown_names_are_not_fuzzy_matched(self):
        self.assertEqual(team_key("Premier League","Unknown FC"),norm("Unknown FC"))

    def test_stale_source_manifest_is_blocked(self):
        now=datetime(2026,12,13,12,tzinfo=timezone.utc)
        self.assertEqual(snapshot_status({"created_at_utc":"2026-12-01T12:00:00Z"},now),"STALE")

    def test_naive_source_timestamp_is_unknown(self):
        now=datetime(2026,12,13,12,tzinfo=timezone.utc)
        self.assertEqual(snapshot_status({"created_at_utc":"2026-12-13T10:00:00"},now),"UNKNOWN")

    def test_fresh_source_timestamp_is_accepted(self):
        now=datetime(2026,12,13,12,tzinfo=timezone.utc)
        self.assertEqual(snapshot_status({"created_at_utc":"2026-12-13T10:00:00Z"},now),"FRESH")

    def test_naive_espn_kickoff_is_rejected(self):
        self.assertIsNone(parse_espn_kickoff("2026-12-20T15:00:00"))

    def test_fixture_horizon_includes_day_21_but_excludes_day_22(self):
        today=datetime(2026,12,13,tzinfo=timezone.utc).date()
        self.assertTrue(within_reconciliation_horizon("2027-01-03",today))
        self.assertFalse(within_reconciliation_horizon("2027-01-04",today))

    def test_fixture_after_latest_espn_date_is_not_compared(self):
        dates=[datetime(2026,12,13,tzinfo=timezone.utc).date(),
               datetime(2026,12,20,tzinfo=timezone.utc).date()]
        self.assertFalse(fixture_date_in_espn_window("2026-12-27",dates))

    def test_fixture_within_espn_event_date_range_is_comparable(self):
        dates=[datetime(2026,12,13,tzinfo=timezone.utc).date(),
               datetime(2026,12,20,tzinfo=timezone.utc).date()]
        self.assertTrue(fixture_date_in_espn_window("2026-12-20",dates))

    def test_empty_espn_event_window_never_marks_fixture_comparable(self):
        self.assertFalse(fixture_date_in_espn_window("2026-12-20",[]))

    def test_kickoff_must_match_within_tolerance(self):
        dt=parse_espn_kickoff("2026-12-20T14:00:00Z")
        self.assertEqual(kickoff_delta_minutes("2026-12-20","15:00",dt),0)
        self.assertEqual(kickoff_delta_minutes("2026-12-20","15:30",dt),-30)

if __name__=="__main__":
    unittest.main()
