import json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from openpyxl import Workbook
from lock_xgmind_drafts import create_xgmind_locks

class XGMindDraftLockTests(unittest.TestCase):
    def setup_inputs(self, root, kickoff=None, team="Home FC", home_age=10, away_age=8):
        root=Path(root); root.mkdir(parents=True,exist_ok=True)
        kickoff=kickoff or datetime(2026,12,14,18,tzinfo=timezone.utc)
        cutoff=datetime(2026,12,13,12,tzinfo=timezone.utc)
        wb=Workbook(); ws=wb.active; ws.title="Bootstrap_137"
        ws.append(["V64 draft metadata"]); ws.append(["snapshot"]); ws.append(["cutoff"])
        headers=["fixture_id","league","home_team","away_team","kickoff_utc","lambda_home","lambda_away",
                 "p_home","p_draw","p_away","score","score_probability","top3","input_cutoff_utc",
                 "xg_snapshot_retrieved_utc","xg_source_sha256","xg_license","home_xg_age_days",
                 "away_xg_age_days","forecast_status"]
        ws.append(headers)
        ws.append(["fixture-hash","Premier League",team,"Away FC",kickoff.isoformat(),1.4,0.9,
                   0.48,0.29,0.23,"1-0",0.16,json.dumps([{"score":"1-0","p":0.16},
                   {"score":"1-1","p":0.12},{"score":"0-0","p":0.11}]),cutoff.isoformat(),
                   (cutoff-timedelta(days=2)).isoformat(),"a"*64,"CC BY 4.0",home_age,away_age,
                   "DRAFT_XG_ONLY_NOT_LOCKED"])
        book=root/"v64.xlsx"; wb.save(book)
        rec={"espn_retrieved_at_utc":cutoff.isoformat(),"open_matchday_retrieved_at_utc":cutoff.isoformat(),
             "records":[{"status":"MATCHED","league":"Premier League","open_home":team,"open_away":"Away FC",
                         "espn_event_id":"event-1","espn_kickoff_utc":kickoff.isoformat()}]}
        rp=root/"reconciliation.json"; rp.write_text(json.dumps(rec))
        return book,rp,kickoff

    def test_future_exactly_matched_draft_is_locked_as_xgmind_only(self):
        with tempfile.TemporaryDirectory() as d:
            book,rec,kickoff=self.setup_inputs(d)
            now=datetime(2026,12,13,13,tzinfo=timezone.utc)
            result=create_xgmind_locks(book,rec,now=now,lock_root=Path(d)/"locks")
            self.assertEqual(result["created"],1)
            lock=json.loads((Path(d)/"locks"/"xgmind-event-1.json").read_text())
            self.assertIsNone(lock["predictions"]["form"])
            self.assertEqual(lock["model_version"],"xgmind-v64-bootstrap-2026-12-13")
            self.assertEqual(lock["data_quality"]["xg_freshness_status"],"FRESH_LE_14D")\n            self.assertEqual(lock["created_at_utc"],now.isoformat())

    def test_past_or_too_close_kickoff_is_not_locked(self):
        with tempfile.TemporaryDirectory() as d:
            kickoff=datetime(2026,12,13,13,5,tzinfo=timezone.utc)
            book,rec,_=self.setup_inputs(d,kickoff)
            now=datetime(2026,12,13,13,tzinfo=timezone.utc)
            result=create_xgmind_locks(book,rec,now=now,lock_root=Path(d)/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"INSUFFICIENT_PREMATCH_LOCK_BUFFER")

    def test_non_exact_fixture_mapping_is_held(self):
        with tempfile.TemporaryDirectory() as d:
            book,rec,kickoff=self.setup_inputs(d)
            obj=json.loads(Path(rec).read_text()); obj["records"][0]["open_home"]="Different Club"; Path(rec).write_text(json.dumps(obj))
            result=create_xgmind_locks(book,rec,now=datetime(2026,12,13,13,tzinfo=timezone.utc),lock_root=Path(d)/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"FIXTURE_RECONCILIATION_NOT_UNIQUE")

if __name__=="__main__": unittest.main()
