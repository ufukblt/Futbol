import csv, hashlib, json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from create_pitchapi_prospective_locks import create_locks

def prediction(score="1-0"):
    return {"lambda_home":1.2,"lambda_away":0.8,"p_home":0.5,"p_draw":0.3,"p_away":0.2,
            "score":score,"score_probability":0.15,"top3":[{"score":score,"p":0.15}]}

class PitchApiProspectiveLockTests(unittest.TestCase):
    def setup_files(self,root,kickoff="2026-12-14T10:00:00Z"):
        matches=root/"matches.json"; matches.write_text(json.dumps({"schema":"pitchapi-match-team-xg-v1","matches":[]}))
        matches_hash=hashlib.sha256(matches.read_bytes()).hexdigest()
        features=root/"features.json"; features.write_text(json.dumps({"schema":"pitchapi-team-strength-input-v1","team_strength":[
            {"league":"Premier League","team_id":"h1","venue":"home","source_snapshot_sha256":"a"*64,"npxg_complete":True,
             "games":5,"observed_at_utc":"2026-12-13T11:58:00Z","source_match_ids":["m1","m2","m3","m4","m5"]},
            {"league":"Premier League","team_id":"a1","venue":"away","source_snapshot_sha256":"b"*64,"npxg_complete":True,
             "games":5,"observed_at_utc":"2026-12-13T11:58:00Z","source_match_ids":["m6","m7","m8","m9","m10"]}]} ))
        rec=root/"rec.json"; rec.write_text(json.dumps({"records":[]}))
        fixtures=root/"fixtures.csv"
        with fixtures.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["league","date","home","away","home_team_id","away_team_id","kickoff_utc","input_cutoff_utc","espn_event_id"])
            w.writeheader(); w.writerow({"league":"Premier League","date":"2026-12-14","home":"Arsenal","away":"Chelsea",
                "home_team_id":"h1","away_team_id":"a1","kickoff_utc":kickoff,
                "input_cutoff_utc":"2026-12-13T11:59:00Z","espn_event_id":"401999001"})
        draft=root/"draft.json"; draft.write_text(json.dumps({"schema":"draft-not-locked","forecasts":[{
            "league":"Premier League","date":"2026-12-14","home":"Arsenal","away":"Chelsea",
            "form":prediction(),"xg":prediction(),"harman50":prediction(),"data_status":"READY",
            "provider_xg_status":"ELIGIBLE","xg_source":"pitchapi_team_last5","history_freshness":{"fresh":True},
            "asof_filter":{"status":"ASOF_FILTERED"},
            "history_provenance":{"normalized_history_file_sha256":matches_hash,"league_history_source_hash_manifest_sha256":"d"*64},
            "xg":{**prediction(),"input_source":"pitchapi_team_last5","source_snapshot_ids":["a"*64,"b"*64]}}]} ))
        return draft,fixtures,matches,features,rec

    def test_locks_only_ready_pitchapi_tracks_before_kickoff(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); draft,fixtures,matches,features,rec=self.setup_files(root)
            now=datetime(2026,12,13,12,tzinfo=timezone.utc)
            result=create_locks(draft,fixtures,matches,features,rec,now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],1)
            lock=result["locks"][0]
            self.assertEqual(lock["data_quality"]["xg_team_feature_source"],"PITCHAPI_ONLY_LAST5_VENUE_SPECIFIC")
            self.assertEqual(lock["predictions"]["xg"]["score"],"1-0")
            self.assertEqual(len(lock["record_sha256"]),64)
            self.assertEqual(lock["home_team_id"],"h1")
            self.assertEqual(lock["away_team_id"],"a1")
            self.assertGreaterEqual(lock["data_quality"]["home_feature_games"],3)
            self.assertGreaterEqual(lock["data_quality"]["away_feature_games"],3)
            self.assertEqual(lock["data_quality"]["asof_filter"]["status"],"ASOF_FILTERED")
            self.assertTrue(all(x.rsplit(":",1)[-1] for x in lock["source_snapshot_ids"]))

    def test_generator_rejects_window_above_server_limit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); draft,fixtures,matches,features,rec=self.setup_files(root)
            now=datetime(2026,12,13,12,tzinfo=timezone.utc)
            with self.assertRaisesRegex(ValueError,"48 hours"):
                create_locks(draft,fixtures,matches,features,rec,now=now,max_hours_to_kickoff=168,lock_root=root/"locks")

    def test_outside_lock_window_is_not_locked(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); draft,fixtures,matches,features,rec=self.setup_files(root,"2026-12-20T10:00:00Z")
            now=datetime(2026,12,13,12,tzinfo=timezone.utc)
            result=create_locks(draft,fixtures,matches,features,rec,now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"OUTSIDE_LOCK_WINDOW")

if __name__=="__main__": unittest.main()
