import unittest
from datetime import datetime,timezone
from prepare_phase1_probe_targets import select_targets

class Phase1ProbeTargetTests(unittest.TestCase):
    def test_selects_nearest_upcoming_fixture_for_each_league(self):
        leagues=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]
        rows=[]
        for i,league in enumerate(leagues):
            rows.append({"league":league,"kickoff_utc":f"2026-12-{14+i:02d}T12:00:00Z",
                         "home_team":f"H{i}","away_team":f"A{i}","is_completed":"false",
                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,
                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z",
                         "primary_source_content_updated_at_utc":"2026-12-12T21:00:00Z",
                         "primary_source_content_sha256":"b"*64,"primary_source_content_freshness_status":"FRESH"})
            rows.append({"league":league,"kickoff_utc":f"2026-12-{15+i:02d}T12:00:00Z",
                         "home_team":f"H{i} later","away_team":f"A{i}","is_completed":"false",
                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,
                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z",
                         "primary_source_content_updated_at_utc":"2026-12-12T21:00:00Z",
                         "primary_source_content_sha256":"b"*64,"primary_source_content_freshness_status":"FRESH"})
        result=select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14)
        self.assertEqual(len(result["targets"]),5)
        self.assertEqual(result["targets"][0]["home_team"],"H0")
        self.assertEqual(result["missing_leagues"],[])

    def test_completed_and_naive_timestamp_rows_are_not_selected(self):
        rows=[]
        for i,league in enumerate(["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]):
            rows.append({"league":league,"kickoff_utc":"2026-12-14T12:00:00Z",
                         "home_team":"H","away_team":"A","is_completed":"true",
                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,
                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z",
                         "primary_source_content_updated_at_utc":"2026-12-12T21:00:00Z",
                         "primary_source_content_sha256":"b"*64,"primary_source_content_freshness_status":"FRESH"})
        result=select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14,require_all=False)
        self.assertEqual(result["targets"],[])
        self.assertEqual(result["completed_rows_skipped"],5)

    def test_stale_upstream_content_is_not_selected_even_if_snapshot_was_just_retrieved(self):
        rows=[]
        for league in ["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]:
            rows.append({"league":league,"kickoff_utc":"2026-12-14T12:00:00Z",
                "home_team":"H","away_team":"A","primary_source":"open-matchday",
                "primary_snapshot_sha256":"a"*64,"primary_retrieved_at_utc":"2026-12-12T22:00:00Z",
                "primary_source_content_updated_at_utc":"2026-12-01T00:00:00Z",
                "primary_source_content_sha256":"b"*64,"primary_source_content_freshness_status":"STALE"})
        result=select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14,require_all=False)
        self.assertEqual(result["targets"],[])
        self.assertEqual(result["invalid_provenance_or_stale_snapshot_rows_skipped"],5)

    def test_missing_league_fixture_fails_closed(self):
        rows=[{"league":"Premier League","kickoff_utc":"2026-12-14T12:00:00Z",
               "home_team":"H","away_team":"A","primary_source":"open-matchday",
               "primary_snapshot_sha256":"a"*64,"primary_retrieved_at_utc":"2026-12-12T22:00:00Z",
                         "primary_source_content_updated_at_utc":"2026-12-12T21:00:00Z",
                         "primary_source_content_sha256":"b"*64,"primary_source_content_freshness_status":"FRESH"}]
        with self.assertRaisesRegex(ValueError,"no eligible upcoming fixture"):
            select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14)

if __name__=="__main__":unittest.main()
