import csv, json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch

from create_prospective_locks import create_locks, team_history_readiness, combine_harman50
from audit_completed_forecasts import audit_completed
from forecast_locker import lock_forecast


class ProspectivePipelineTests(unittest.TestCase):
    def write_normalized_inputs(self, root, now, overdue=False, stale=False):
        fixtures=[]
        observations=[]
        aliases={}
        snapshot="a"*64
        for i in range(10):
            day=now.date()-timedelta(days=(30-i if stale else 10-i))
            pairs=[
                (f"a{i}","A",f"C{i}",1,0),
                (f"b{i}",f"D{i}","B",0,1),
            ]
            for key,home,away,hg,ag in pairs:
                kickoff=datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc)+timedelta(hours=15)
                fixtures.append({
                    "match_key":key,"league":"Premier League",
                    "kickoff_utc":kickoff.isoformat().replace("+00:00","Z"),
                    "home_team":home,"away_team":away,
                    "match_status":"COMPLETED","is_completed":"true",
                    "primary_source":"open-matchday","primary_snapshot_sha256":"b"*64,
                    "primary_retrieved_at_utc":now.isoformat()
                })
                aliases[home]=home.lower()
                aliases[away]=away.lower()
                for field,value in (("home_goals",hg),("away_goals",ag)):
                    observations.append({
                        "match_key":key,"source":"open-matchday","field":field,
                        "value":str(value),
                        "observed_at_utc":now.isoformat().replace("+00:00","Z"),
                        "evidence_status":"COMPLETED_MATCH_STAT","snapshot_sha256":snapshot
                    })
        if overdue:
            past=now-timedelta(hours=24)
            fixtures.append({
                "match_key":"overdue","league":"Premier League",
                "kickoff_utc":past.isoformat().replace("+00:00","Z"),
                "home_team":"A","away_team":"B",
                "match_status":"SCHEDULED_OR_UNKNOWN","is_completed":"false",
                "primary_source":"open-matchday","primary_snapshot_sha256":"b"*64,
                "primary_retrieved_at_utc":now.isoformat()
            })
            aliases["A"]="a";aliases["B"]="b"
        target=now+timedelta(days=1)
        fixtures.append({
            "match_key":"target","league":"Premier League",
            "kickoff_utc":target.isoformat().replace("+00:00","Z"),
            "home_team":"A","away_team":"B",
            "match_status":"SCHEDULED_OR_UNKNOWN","is_completed":"false",
            "primary_source":"open-matchday","primary_snapshot_sha256":"b"*64,
            "primary_retrieved_at_utc":now.isoformat()
        })
        fixture_path=root/"normalized_fixtures.csv"
        observation_path=root/"normalized_observations.csv"
        alias_path=root/"aliases.json"
        with fixture_path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["match_key","league","kickoff_utc","home_team","away_team","match_status","is_completed","primary_source","primary_snapshot_sha256","primary_retrieved_at_utc"])
            w.writeheader();w.writerows(fixtures)
        with observation_path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["match_key","source","field","value","observed_at_utc","evidence_status","snapshot_sha256"])
            w.writeheader();w.writerows(observations)
        alias_path.write_text(json.dumps({"aliases":{"Premier League":{"Open-Matchday":aliases}}}),encoding="utf-8")
        return fixture_path,observation_path,alias_path

    def write_manifests(self, root, now, event_id="e1"):
        kickoff=now+timedelta(days=1)
        rec={
            "created_at_utc":now.isoformat(),
            "open_matchday_retrieved_at_utc":now.isoformat(),
            "espn_retrieved_at_utc":now.isoformat(),
            "records":[{"status":"MATCHED","espn_event_id":event_id,
                        "league":"Premier League","open_home":"A","open_away":"B"}]
        }
        espn={"created_at_utc":now.isoformat(),"events":[{
            "event_id":event_id,"league_slug":"eng.1","kickoff_utc":kickoff.isoformat(),
            "status_state":"pre","completed":False
        }]}
        op={"created_at_utc":now.isoformat(),
            "upstream_build_summary":{"generated_at_utc":now.isoformat(),"freshness_status":"FRESH","sha256":"c"*64},
            "records":[
                {"dataset":"fixtures","sha256":"b"*64,"retrieved_at_utc":now.isoformat(),"upstream_build_summary_sha256":"c"*64},
                {"dataset":"results","league":"Premier League","sha256":"a"*64,"retrieved_at_utc":now.isoformat(),
                 "upstream_build_summary_sha256":"c"*64,
                 "upstream_latest_result_date":(now.date()-timedelta(days=1)).isoformat()}
            ]}
        for name,obj in (("rec.json",rec),("espn.json",espn),("open.json",op)):
            (root/name).write_text(json.dumps(obj),encoding="utf-8")
        return root/"rec.json",root/"espn.json",root/"open.json"

    def test_create_lock_uses_normalized_history_and_records_missing_fields(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            prediction={"lambda_home":1.2,"lambda_away":0.8,"score":"1-0"}
            with patch("create_prospective_locks.predict",return_value=prediction):
                result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                    now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],1)
            locked=json.loads((root/"locks"/"eng-1-e1.json").read_text())
            self.assertEqual(locked["data_quality"]["confirmed_lineups"],"NOT_AVAILABLE")
            self.assertIn("harman50",locked["predictions"])
            self.assertEqual(locked["predictions"]["xg"],None)
            self.assertEqual(locked["predictions"]["harman50"],None)
            self.assertEqual(locked["model_version"],"repository-core-v1-research-only")
            self.assertEqual(locked["data_quality"]["model_parity_to_v26_workbook"],"NOT_VERIFIED")
            self.assertEqual(locked["data_quality"]["production_release_status"],"HOLD_RESEARCH_ONLY")
            self.assertEqual(len(locked["model_code_sha256"]),64)
            self.assertEqual(len(locked["lock_pipeline_code_sha256"]),64)
            self.assertTrue(any(x.startswith("normalized-observations:") for x in locked["source_snapshot_ids"]))

    def test_missing_workbook_does_not_create_locks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            result=create_locks(p/"missing.xlsx",p/"r.json",p/"e.json",p/"o.json",
                                now=datetime(2026,12,9,tzinfo=timezone.utc),lock_root=p/"locks")
            self.assertEqual(result["reason"],"CANONICAL_WORKBOOK_NOT_PRESENT")

    def test_missing_normalized_history_does_not_create_locks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);now=datetime(2026,12,13,tzinfo=timezone.utc)
            workbook=p/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(p,now)
            result=create_locks(workbook,rec,espn,op,now=now,lock_root=p/"locks")
            self.assertEqual(result["reason"],"NORMALIZED_HISTORY_OR_SOURCE_ARTIFACT_NOT_PRESENT")
            self.assertEqual(result["created"],0)

    def test_overdue_unresolved_fixture_blocks_entire_league(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now,overdue=True)
            with patch("create_prospective_locks.predict",return_value={"score":"1-0"}):
                result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                    now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"LEAGUE_RESULT_SOURCE_INELIGIBLE")
            self.assertIn("OVERDUE_UNRESOLVED_FIXTURES",
                          result["skipped_records"][0]["league_result_freshness"]["reasons"])

    def test_stale_latest_result_blocks_entire_league(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now,stale=True)
            op_obj=json.loads(op.read_text())
            op_obj["records"][1]["upstream_latest_result_date"]=(now.date()-timedelta(days=21)).isoformat()
            op.write_text(json.dumps(op_obj),encoding="utf-8")
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertIn("LATEST_RESULT_STALE",
                          result["skipped_records"][0]["league_result_freshness"]["reasons"])

    def test_completed_event_writes_separate_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            kickoff=now-timedelta(hours=2)
            lock_root=p/"locks";audit_root=p/"audits"
            payload={"forecast_id":"eng-1-e1","created_at_utc":(kickoff-timedelta(hours=2)).isoformat(),
                "kickoff_utc":kickoff.isoformat(),"input_cutoff_utc":(kickoff-timedelta(hours=2)).isoformat(),
                "league":"Premier League","home":"A","away":"B","model_version":"v1",
                "source_event_id":"e1","source_snapshot_ids":["snap"],"data_quality":{},
                "predictions":{"form":{"score":"1-0"},"xg":None,"harman50":None}}
            lock_forecast(payload,now=kickoff-timedelta(hours=1),root=lock_root)
            espn=p/"espn.json"
            espn.write_text(json.dumps({"created_at_utc":now.isoformat(),"events":[
                {"event_id":"e1","completed":True,
                 "teams":[{"home_away":"home","score":"2"},{"home_away":"away","score":"1"}]}
            ]}))
            result=audit_completed(espn,lock_root,audit_root,now=now)
            self.assertEqual(result["created"],1)
            self.assertTrue((audit_root/"eng-1-e1.json").exists())
            locked=json.loads((lock_root/"eng-1-e1.json").read_text())
            self.assertEqual(locked["predictions"]["form"]["score"],"1-0")

    def test_history_readiness_requires_ten_prior_matches_and_freshness(self):
        now=datetime(2026,12,9,16,tzinfo=timezone.utc)
        rows=[]
        for i in range(10):
            day=now.date()-timedelta(days=10-i)
            rows.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c",
                "date":day,"hg":1,"ag":0,"hxg":1.1,"axg":0.7})
            rows.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b",
                "date":day,"hg":0,"ag":1,"hxg":0.7,"axg":1.1})
        ready=team_history_readiness(rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["home_prior_matches"],10)
        self.assertTrue(ready["xg_window_complete"])
        nine=team_history_readiness(rows[2:],"Premier League","a","b",now+timedelta(days=1))
        self.assertFalse(nine["ready"])
        stale_rows=[]
        for i in range(10):
            day=now.date()-timedelta(days=30-i)
            stale_rows.append({"league":"Premier League","home":"A","away":"C","home_key":"a","away_key":"c",
                "date":day,"hg":1,"ag":0,"hxg":1.1,"axg":0.7})
            stale_rows.append({"league":"Premier League","home":"C","away":"B","home_key":"c","away_key":"b",
                "date":day,"hg":0,"ag":1,"hxg":0.7,"axg":1.1})
        stale=team_history_readiness(stale_rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertFalse(stale["ready"])
        self.assertFalse(stale["fresh_history"])

    def test_history_readiness_excludes_same_day_and_other_league(self):
        now=datetime(2026,12,9,16,tzinfo=timezone.utc)
        rows=[{"league":"Premier League","home":"A","away":"B","home_key":"a","away_key":"b",
            "date":now.date(),"hg":1,"ag":0,"hxg":1.1,"axg":0.7}]
        result=team_history_readiness(rows,"Premier League","a","b",now+timedelta(days=1))
        self.assertEqual(result["home_prior_matches"],1)
        other=team_history_readiness(rows,"La Liga","a","b",now+timedelta(days=1))
        self.assertEqual(other["home_prior_matches"],0)

    def test_source_snapshot_mismatch_prevents_lock(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,9,16,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            rec_obj=json.loads(rec.read_text())
            rec_obj["open_matchday_retrieved_at_utc"]=(now-timedelta(minutes=1)).isoformat()
            rec.write_text(json.dumps(rec_obj))
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["reason"],"RECONCILIATION_SOURCE_SNAPSHOT_MISMATCH")
            self.assertEqual(result["created"],0)



    def test_normalized_result_hash_must_match_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            with observations.open(encoding="utf-8") as f:
                rows=list(csv.DictReader(f))
            rows[0]["snapshot_sha256"]="c"*64
            with observations.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys())
                w.writeheader();w.writerows(rows)
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["reason"],"NORMALIZED_RESULT_SOURCE_HASH_OR_CAPTURE_MISMATCH")
            self.assertEqual(result["created"],0)


    def test_harman50_is_arithmetic_mean_and_requires_both_arms(self):
        form={"lambda_home":1.2,"lambda_away":0.8}
        xg={"lambda_home":0.8,"lambda_away":1.0}
        result=combine_harman50(form,xg)
        self.assertEqual(result["lambda_home"],1.0)
        self.assertEqual(result["lambda_away"],0.9)
        self.assertIsNone(combine_harman50(form,None))
        self.assertIsNone(combine_harman50(None,xg))


    def test_missing_upstream_build_provenance_blocks_locks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            op_obj=json.loads(op.read_text());op_obj.pop("upstream_build_summary")
            op.write_text(json.dumps(op_obj),encoding="utf-8")
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["reason"],"MISSING_OR_INVALID_UPSTREAM_BUILD_PROVENANCE")
            self.assertEqual(result["created"],0)

    def test_stale_upstream_build_blocks_locks_even_when_download_is_fresh(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            op_obj=json.loads(op.read_text())
            op_obj["upstream_build_summary"]["generated_at_utc"]=(now-timedelta(hours=100)).isoformat()
            op_obj["upstream_build_summary"]["freshness_status"]="STALE"
            op.write_text(json.dumps(op_obj),encoding="utf-8")
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["reason"],"STALE_OR_FUTURE_UPSTREAM_BUILD")
            self.assertEqual(result["created"],0)

    def test_upstream_latest_result_date_must_match_normalized_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime(2026,12,13,10,tzinfo=timezone.utc)
            workbook=root/"source.xlsx";workbook.write_bytes(b"test")
            rec,espn,op=self.write_manifests(root,now)
            fixtures,observations,aliases=self.write_normalized_inputs(root,now)
            op_obj=json.loads(op.read_text())
            op_obj["records"][1]["upstream_latest_result_date"]=(now.date()-timedelta(days=2)).isoformat()
            op.write_text(json.dumps(op_obj),encoding="utf-8")
            result=create_locks(workbook,rec,espn,op,fixtures,observations,aliases,
                                now=now,lock_root=root/"locks")
            self.assertEqual(result["created"],0)
            self.assertIn("UPSTREAM_LATEST_RESULT_DATE_MISMATCH",
                          result["skipped_records"][0]["league_result_freshness"]["reasons"])

if __name__=="__main__":
    unittest.main()
