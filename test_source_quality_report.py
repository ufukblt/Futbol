import unittest
from datetime import datetime, timezone, timedelta
from build_source_quality_report import build_report

class SourceQualityReportTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = [
            {"match_key":"EPL-001","league":"Premier League","kickoff_utc":"2026-12-13T15:00:00Z","home_team":"A","away_team":"B"},
            {"match_key":"LL-001","league":"La Liga","kickoff_utc":"2026-12-13T17:00:00Z","home_team":"C","away_team":"D"},
        ]
        self.now = datetime(2026,12,12,12,0,tzinfo=timezone.utc)

    def test_coverage_and_orphan_are_explicit(self):
        obs = [
            {"match_key":"EPL-001","source":"pitchapi","field":"xg","value":"1.25","observed_at_utc":"2026-12-12T10:00:00Z"},
            {"match_key":"UNKNOWN","source":"pitchapi","field":"xg","value":"0.8","observed_at_utc":"2026-12-12T10:00:00Z"},
        ]
        r = build_report(self.fixtures, obs, self.now)
        self.assertEqual(r["orphan_observation_rows"], 1)
        g = r["groups"][0]
        self.assertEqual(g["matches_with_value"], 1)
        self.assertEqual(g["coverage_pct"], 100.0)

    def test_blank_is_not_zero_and_stale_is_flagged(self):
        obs = [
            {"match_key":"EPL-001","source":"manual","field":"probable_lineup","value":"","observed_at_utc":"2026-12-10T00:00:00Z"},
        ]
        r = build_report(self.fixtures, obs, self.now)
        g = r["groups"][0]
        self.assertEqual(g["matches_with_value"], 0)
        self.assertEqual(g["freshness_status"], "STALE")

    def test_duplicate_rows_are_flagged(self):
        obs = [
            {"match_key":"EPL-001","source":"book","field":"odds","value":"2.1","observed_at_utc":"2026-12-12T10:00:00Z"},
            {"match_key":"EPL-001","source":"book","field":"odds","value":"2.2","observed_at_utc":"2026-12-12T11:00:00Z"},
        ]
        r = build_report(self.fixtures, obs, self.now)
        self.assertEqual(r["groups"][0]["duplicate_match_rows"], 1)

    def test_naive_timestamp_is_invalid_and_unknown_field_freshness_unknown(self):
        obs = [
            {"match_key":"LL-001","source":"manual","field":"referee","value":"X","observed_at_utc":"2026-12-12T10:00:00"},
        ]
        r = build_report(self.fixtures, obs, self.now)
        self.assertEqual(r["invalid_or_missing_observation_timestamps"], 1)
        self.assertEqual(r["groups"][0]["freshness_status"], "UNKNOWN")

    def test_expected_matrix_emits_zero_coverage_rows(self):
        expected = [{"league":"La Liga","source":"pitchapi","field":"xg"}]
        r = build_report(self.fixtures, [], self.now, expected=expected)
        self.assertEqual(len(r["groups"]), 1)
        self.assertEqual(r["groups"][0]["matches_with_value"], 0)
        self.assertEqual(r["groups"][0]["coverage_pct"], 0.0)
        self.assertEqual(r["groups"][0]["freshness_status"], "UNKNOWN")

    def test_private_store_and_disabled_sources_are_not_reported_as_zero_csv_coverage(self):
        expected = [
            {"league":"Premier League","source":"pitchapi","field":"xg","storage_scope":"private_supabase"},
            {"league":"Premier League","source":"strikerapi","field":"lineup","storage_scope":"disabled"},
        ]
        r = build_report(self.fixtures, [], self.now, expected=expected)
        by_source = {g["source"]:g for g in r["groups"]}
        self.assertIsNone(by_source["pitchapi"]["coverage_pct"])
        self.assertEqual(by_source["pitchapi"]["freshness_status"],"SEPARATE_PRIVATE_STORE")
        self.assertIsNone(by_source["strikerapi"]["coverage_pct"])
        self.assertEqual(by_source["strikerapi"]["freshness_status"],"DISABLED_OPTIONAL_SOURCE")

    def test_scoped_denominator_uses_only_eligible_fixtures(self):
        fixtures = [dict(self.fixtures[0], espn_eligible="true"), dict(self.fixtures[1], espn_eligible="false")]
        expected = [{"league":"Premier League","source":"espn","field":"event_id","scope_column":"espn_eligible"}]
        obs = [{"match_key":"EPL-001","source":"espn","field":"event_id","value":"id1","observed_at_utc":"2026-12-12T10:00:00Z"}]
        r = build_report(fixtures, obs, self.now, expected=expected)
        g = r["groups"][0]
        self.assertEqual(g["fixture_count"],1)
        self.assertEqual(g["total_league_fixture_count"],1)
        self.assertEqual(g["coverage_pct"],100.0)

    def test_duplicate_fixture_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate fixture"):
            build_report(self.fixtures + [self.fixtures[0]], [], self.now)


    def test_completed_match_stats_use_completed_fixture_denominator(self):
        fixtures = [
            {"match_key":"P1","league":"Premier League","kickoff_utc":"2026-12-01T15:00:00Z","home_team":"A","away_team":"B","is_completed":"true"},
            {"match_key":"P2","league":"Premier League","kickoff_utc":"2026-12-20T15:00:00Z","home_team":"C","away_team":"D","is_completed":"false"},
            {"match_key":"P3","league":"Premier League","kickoff_utc":"2026-12-27T15:00:00Z","home_team":"E","away_team":"F","is_completed":"false"},
        ]
        observations = [{"match_key":"P1","source":"open-matchday","field":"home_shots","value":"12","observed_at_utc":"2026-12-12T10:00:00Z"}]
        expected = [{"league":"Premier League","source":"open-matchday","field":"home_shots","scope_column":"is_completed"}]
        r = build_report(fixtures, observations, self.now, expected=expected)
        g = r["groups"][0]
        self.assertEqual(g["fixture_count"],1)
        self.assertEqual(g["total_league_fixture_count"],3)
        self.assertEqual(g["matches_with_value"],1)
        self.assertEqual(g["coverage_pct"],100.0)

if __name__ == "__main__":
    unittest.main()
