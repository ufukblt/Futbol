import csv, hashlib, json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from pitchapi_forecast_lock_builder import build_lock_payload

class PitchAPIForecastLockBuilderTests(unittest.TestCase):
    def make_inputs(self, root, *, ready=True, cutoff="2026-12-13T17:00:00Z"):
        root=Path(root)
        history={
            "schema":"pitchapi-match-team-xg-v1",
            "source_window":{"from":"2026-10-14","to":"2026-12-13"},
            "matches_normalized":3,
            "matches":[{"npxg_complete":True},{"npxg_complete":True},{"npxg_complete":True}]
        }
        hp=root/"history.json"
        hp.write_text(json.dumps(history,sort_keys=True),encoding="utf-8")
        history_sha=hashlib.sha256(hp.read_bytes()).hexdigest()
        home_hash="a"*64; away_hash="b"*64; fixture_hash="c"*64; league_hash="d"*64
        strength={
            "schema":"pitchapi-team-strength-input-v1","competition_scope":"league_only",
            "window_last_n":5,"minimum_games":3,
            "team_strength":[
                {"league":"Premier League","team":"Arsenal","team_id":"home1","venue":"home",
                 "source_snapshot_sha256":home_hash,"observed_at_utc":"2026-12-13T16:50:00Z","npxg_complete":True},
                {"league":"Premier League","team":"Chelsea","team_id":"away1","venue":"away",
                 "source_snapshot_sha256":away_hash,"observed_at_utc":"2026-12-13T16:50:00Z","npxg_complete":True}
            ]
        }
        sp=root/"strength.json"; sp.write_text(json.dumps(strength),encoding="utf-8")
        fp=root/"fixtures.csv"
        with fp.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["fixture_id","league","date","home","away","home_team_id","away_team_id",
                "kickoff_utc","input_cutoff_utc","espn_event_id","fixture_reconciliation_sha256"])
            w.writeheader()
            w.writerow({"fixture_id":"Premier League:123456","league":"Premier League","date":"2026-12-13",
                "home":"Arsenal","away":"Chelsea","home_team_id":"home1","away_team_id":"away1",
                "kickoff_utc":"2026-12-13T18:00:00Z","input_cutoff_utc":cutoff,
                "espn_event_id":"123456","fixture_reconciliation_sha256":fixture_hash})
        summary={"score":"1-0","lambda_home":1.3,"lambda_away":0.8,"p_home":0.5,"p_draw":0.3,
                 "p_away":0.2,"score_probability":0.2}
        forecast={
            "date":"2026-12-13","league":"Premier League","home":"Arsenal","away":"Chelsea",
            "input_cutoff_utc":cutoff,"kickoff_utc":"2026-12-13T18:00:00Z",
            "data_status":"READY" if ready else "STALE_TEAM_HISTORY",
            "provider_xg_status":"ELIGIBLE",
            "history_freshness":{"fresh":True,"max_age_days":14},
            "asof_filter":{"status":"ASOF_FILTERED"},
            "history_provenance":{"normalized_history_file_sha256":history_sha,
                "league_history_source_hash_manifest_sha256":league_hash,
                "source_snapshot_sha256s":[home_hash,away_hash],"provider_match_ids":["m1","m2","m3"]},
            "form":dict(summary),"xg":{**summary,"input_source":"pitchapi_team_last5",
                "source_snapshot_ids":[home_hash,away_hash],
                "observed_at_utc":["2026-12-13T16:50:00Z","2026-12-13T16:50:00Z"]},
            "harman50":dict(summary)
        }
        dp=root/"draft.json"; dp.write_text(json.dumps({"schema":"draft-not-locked","forecasts":[forecast]}),encoding="utf-8")
        return dp,fp,hp,sp

    def test_creates_private_lock_only_with_three_ready_models_and_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            dp,fp,hp,sp=self.make_inputs(td)
            out=build_lock_payload(dp,fp,hp,sp,now=datetime(2026,12,13,17,5,tzinfo=timezone.utc),
                                   lock_root=Path(td)/"locks")
        self.assertEqual(out["schema"],"pitchapi-forecast-locks-v1")
        self.assertEqual(len(out["locks"]),1)
        lock=out["locks"][0]
        self.assertEqual(lock["forecast_id"],"premier-league-123456")
        self.assertEqual(set(lock["predictions"]),{"form","xg","harman50"})
        self.assertEqual(len(lock["source_snapshot_ids"]),5)
        self.assertTrue(all(x.rsplit(":",1)[-1] and len(x.rsplit(":",1)[-1])==64 for x in lock["source_snapshot_ids"]))
        self.assertEqual(len(lock["record_sha256"]),64)
        self.assertLess(lock["input_cutoff_utc"],lock["created_at_utc"])
        self.assertEqual(lock["data_quality"]["xg_team_feature_source"],"PITCHAPI_ONLY_LAST5_VENUE_SPECIFIC")

    def test_blocks_forecast_when_any_model_track_is_missing(self):
        with tempfile.TemporaryDirectory() as td:
            dp,fp,hp,sp=self.make_inputs(td)
            d=json.loads(dp.read_text()); d["forecasts"][0]["harman50"]=None; dp.write_text(json.dumps(d))
            out=build_lock_payload(dp,fp,hp,sp,now=datetime(2026,12,13,17,5,tzinfo=timezone.utc),
                                   lock_root=Path(td)/"locks")
        self.assertEqual(out["locks"],[])
        self.assertEqual(out["skipped"],1)

    def test_blocks_snapshot_older_than_twelve_hours(self):
        with tempfile.TemporaryDirectory() as td:
            dp,fp,hp,sp=self.make_inputs(td,cutoff="2026-12-13T04:00:00Z")
            out=build_lock_payload(dp,fp,hp,sp,now=datetime(2026,12,13,17,5,tzinfo=timezone.utc),
                                   lock_root=Path(td)/"locks")
        self.assertEqual(out["locks"],[])
        self.assertIn("INPUT_SNAPSHOT_OLDER_THAN_12_HOURS",out["skipped_records"][0]["reason"])

if __name__=="__main__":
    unittest.main()
