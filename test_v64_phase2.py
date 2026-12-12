import hashlib, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from v64_provider_adapters import SnapshotStore, ProviderError, parse_aware
from lineup_data_pipeline import normalize_lineup_record, player_minutes_summary
from injury_suspension_registry import normalize_absence
from odds_snapshot_pipeline import normalize_odds_row, derive_observed_window, no_vig_1x2
from source_quality_report import build_quality_report

KICK="2026-12-14T18:00:00Z"
class V64Phase2Tests(unittest.TestCase):
    def test_snapshot_hash_and_source_identity(self):
        with tempfile.TemporaryDirectory() as d:
            s=SnapshotStore(d).save("strikerapi","evt-1",{"xg":0.7},"2026-12-14T17:00:00Z",KICK,
                                    "2026-12-14T17:01:00Z",storage_allowed=True)
            self.assertEqual(s.source_record_id,"evt-1")
            self.assertTrue(s.pre_kickoff_verified)
            self.assertEqual(s.sha256,hashlib.sha256(Path(s.path).read_bytes()).hexdigest())
    def test_snapshot_storage_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ProviderError):
                SnapshotStore(d).save("x","id",{},"2026-12-14T17:00:00Z",KICK,storage_allowed=False)
    def test_post_kickoff_or_naive_event_time_is_not_verified(self):
        with tempfile.TemporaryDirectory() as d:
            s=SnapshotStore(d).save("x","id",{},"2026-12-14T18:01:00Z",KICK,
                                    "2026-12-14T18:02:00Z",storage_allowed=True)
            self.assertFalse(s.pre_kickoff_verified)
            self.assertIsNone(parse_aware("2026-12-14T17:00:00"))
    def test_confirmed_and_probable_lineups_remain_distinct(self):
        base={"match_id":"m","team_id":"t","player_id":"p","source_id":"official",
              "published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z"}
        a=normalize_lineup_record({**base,"lineup_role":"confirmed_starting_xi"},KICK)
        b=normalize_lineup_record({**base,"lineup_role":"probable_starting_xi"},KICK)
        self.assertNotEqual(a["lineup_role"],b["lineup_role"])
        self.assertTrue(a["model_eligible"] and b["model_eligible"])
    def test_missing_lineup_timestamp_is_unknown(self):
        r=normalize_lineup_record({"lineup_role":"confirmed_starting_xi"},KICK)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertFalse(r["model_eligible"])
    def test_squad_absence_does_not_become_injury(self):
        r=normalize_absence({"status":"absent_from_squad","source_url":"https://club.example/news",
                             "published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z"},KICK)
        self.assertEqual(r["model_status"],"ABSENT_REASON_UNKNOWN")
        self.assertFalse(r["model_eligible"])
    def test_minutes_last5_requires_five_prior_rows(self):
        rows=[{"kickoff_at":f"2026-12-{d:02d}T12:00:00Z","minutes":90} for d in range(1,5)]
        self.assertIsNone(player_minutes_summary(rows,KICK)["last5_minutes"])
    def test_odds_reject_post_kickoff(self):
        r=normalize_odds_row({"observed_at":"2026-12-14T18:01:00Z","decimal_odds":2.1,
                               "bookmaker":"B","market":"1x2","outcome":"1"},KICK)
        self.assertFalse(r["model_eligible"])
    def test_one_odds_snapshot_never_creates_movement_or_open_close(self):
        r={"model_eligible":True,"observed_at":"2026-12-14T16:00:00Z","decimal_odds":2.0}
        out=derive_observed_window([r])
        self.assertEqual(out["status"],"SINGLE_SNAPSHOT_NO_MOVEMENT")
        self.assertIsNone(out["true_opening_price"])
        self.assertIsNone(out["true_closing_price"])
    def test_two_snapshots_are_observed_change_not_true_open_close(self):
        rows=[{"model_eligible":True,"observed_at":"2026-12-14T15:00:00Z","decimal_odds":2.0},
              {"model_eligible":True,"observed_at":"2026-12-14T17:00:00Z","decimal_odds":1.8}]
        out=derive_observed_window(rows)
        self.assertAlmostEqual(out["observed_change_pct"],-10.0)
        self.assertIsNone(out["true_opening_price"])
    def test_no_vig_requires_complete_1x2(self):
        self.assertIsNone(no_vig_1x2([{"model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2.0}]))
        p=no_vig_1x2([{"model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2.0},
                      {"model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3.0},
                      {"model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4.0}])
        self.assertAlmostEqual(sum(p.values()),1.0)
    def test_quality_denominator_unknown_is_not_zero(self):
        r=build_quality_report([], [{"league":"PL","source_id":"x","field":"xg","fixture_id":"m",
                                     "status":"UNKNOWN"}])
        self.assertIsNone(r["groups"][0]["coverage_pct"])
        self.assertEqual(r["groups"][0]["status"],"UNKNOWN_DENOMINATOR")

if __name__=="__main__": unittest.main()
