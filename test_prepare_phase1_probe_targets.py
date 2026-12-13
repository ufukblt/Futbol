import unittest
from datetime import datetime,timezone
from prepare_phase1_probe_targets import select_targets

class Phase1ProbeTargetTests(unittest.TestCase):
    def test_selects_nearest_upcoming_fixture_for_each_league(self):
        leagues=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]
        rows=[]
        for i,league in enumerate(leagues):
            rows.append({"league":league,"kickoff_utc":f"2026-12-{14+i:02d}T12:00:00Z",
                         "home_team":f"H{i}","away_team":f"A{i}","is_completed":"false",\n                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,\n                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z"})
            rows.append({"league":league,"kickoff_utc":f"2026-12-{15+i:02d}T12:00:00Z",
                         "home_team":f"H{i} later","away_team":f"A{i}","is_completed":"false",\n                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,\n                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z"})
        result=select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14)
        self.assertEqual(len(result["targets"]),5)
        self.assertEqual(result["targets"][0]["home_team"],"H0")
        self.assertEqual(result["missing_leagues"],[])

    def test_completed_and_naive_timestamp_rows_are_not_selected(self):
        rows=[]
        for i,league in enumerate(["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]):
            rows.append({"league":league,"kickoff_utc":"2026-12-14T12:00:00Z",
                         "home_team":"H","away_team":"A","is_completed":"true",\n                         "primary_source":"open-matchday","primary_snapshot_sha256":"a"*64,\n                         "primary_retrieved_at_utc":"2026-12-12T22:00:00Z"})
        result=select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14,require_all=False)
        self.assertEqual(result["targets"],[])
        self.assertEqual(result["completed_rows_skipped"],5)

    def test_missing_league_fixture_fails_closed(self):
        rows=[{"league":"Premier League","kickoff_utc":"2026-12-14T12:00:00Z",
               "home_team":"H","away_team":"A","primary_source":"open-matchday",\n               "primary_snapshot_sha256":"a"*64,"primary_retrieved_at_utc":"2026-12-12T22:00:00Z"}]
        with self.assertRaisesRegex(ValueError,"no eligible upcoming fixture"):
            select_targets(rows,now=datetime(2026,12,13,tzinfo=timezone.utc),days=14)

if __name__=="__main__":unittest.main()
