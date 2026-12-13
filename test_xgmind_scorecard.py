import tempfile, unittest, json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from forecast_locker import lock_forecast, audit_result
from evaluate_xgmind_scorecard import evaluate, cluster_bootstrap

class XGMindScorecardTests(unittest.TestCase):
    def payload(self, fid, kickoff, xg=True):
        created = kickoff - timedelta(hours=3)
        pred = {"lambda_home":1.4,"lambda_away":0.9,"score":"1-0",
                "score_probability":0.16,"top3":[{"score":"1-0","p":0.16},
                {"score":"1-1","p":0.12},{"score":"0-0","p":0.11}],
                "p_home":0.48,"p_draw":0.29,"p_away":0.23}
        return {"forecast_id":fid,"created_at_utc":created.isoformat(),
                "kickoff_utc":kickoff.isoformat(),"input_cutoff_utc":(created-timedelta(minutes=1)).isoformat(),
                "league":"Premier League","home":"Home FC","away":"Away FC","model_version":"xgmind-test-v1",
                "source_event_id":fid,"source_snapshot_ids":["snapshot:test"],
                "predictions":{"form":None,"xg":pred if xg else None,"harman50":None},
                "data_quality":{"xg":"TEST_FIXTURE"}}

    def test_scores_only_verified_locked_xg_track(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            locks=root/"locks"; audits=root/"audits"; out=root/"out"
            lock_forecast(self.payload("match-1",kickoff),now=kickoff-timedelta(hours=2),root=locks)
            audit_result("match-1",{"home":1,"away":0,"source":"ESPN","source_event_id":"match-1"},
                         audited_at=(kickoff+timedelta(hours=3)).isoformat(),root=audits,lock_root=locks)
            report=evaluate(locks,audits,out,iterations=200)
            self.assertEqual(report["scored_forecasts"],1)
            self.assertEqual(report["overall"]["exact_top1_pct"],100.0)
            self.assertEqual(report["overall"]["top3_coverage_pct"],100.0)
            self.assertTrue((out/"match_level_scores.csv").exists())

    def test_missing_result_is_excluded_not_scored(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            lock_forecast(self.payload("match-2",kickoff),now=kickoff-timedelta(hours=2),root=root/"locks")
            report=evaluate(root/"locks",root/"audits",root/"out",iterations=10)
            self.assertEqual(report["scored_forecasts"],0)
            self.assertEqual(report["excluded_reasons"],{"RESULT_NOT_AVAILABLE":1})

    def test_null_xg_track_is_not_scored(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            lock_forecast(self.payload("match-3",kickoff,xg=False),now=kickoff-timedelta(hours=2),root=root/"locks")
            report=evaluate(root/"locks",root/"audits",root/"out",iterations=10)
            self.assertEqual(report["scored_forecasts"],0)
            self.assertEqual(report["excluded_reasons"],{"XG_TRACK_UNAVAILABLE":1})

    def test_audit_event_must_match_locked_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            lock_forecast(self.payload("match-4",kickoff),now=kickoff-timedelta(hours=2),root=root/"locks")
            audit_result("match-4",{"home":1,"away":0,"source":"ESPN","source_event_id":"wrong-event"},
                         audited_at=(kickoff+timedelta(hours=3)).isoformat(),root=root/"audits",lock_root=root/"locks")
            report=evaluate(root/"locks",root/"audits",root/"out",iterations=10)
            self.assertEqual(report["scored_forecasts"],0)
            self.assertEqual(report["excluded_reasons"],{"RESULT_EVENT_ID_MISMATCH":1})

    def test_tampered_lock_is_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            lock_forecast(self.payload("match-5",kickoff),now=kickoff-timedelta(hours=2),root=root/"locks")
            path=root/"locks"/"match-5.json"; obj=json.loads(path.read_text()); obj["home"]="Tampered"; path.write_text(json.dumps(obj))
            report=evaluate(root/"locks",root/"audits",root/"out",iterations=10)
            self.assertEqual(report["excluded_reasons"],{"LOCK_HASH_MISMATCH":1})

    def test_non_xgmind_model_track_is_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); kickoff=datetime(2026,12,1,18,tzinfo=timezone.utc)
            payload=self.payload("match-core",kickoff)
            payload["model_version"]="core-v1-historical-parity"
            lock_forecast(payload,now=kickoff-timedelta(hours=2),root=root/"locks")
            audit_result("match-core",{"home":1,"away":0,"source":"ESPN","source_event_id":"match-core"},
                         audited_at=(kickoff+timedelta(hours=3)).isoformat(),root=root/"audits",lock_root=root/"locks")
            report=evaluate(root/"locks",root/"audits",root/"out",iterations=10)
            self.assertEqual(report["scored_forecasts"],0)
            self.assertEqual(report["excluded_reasons"],{"NOT_XGMIND_MODEL_VERSION":1})

    def test_date_cluster_bootstrap_requires_multiple_dates(self):
        self.assertEqual(cluster_bootstrap([{"date":"2026-12-01"}])["iterations"],0)

if __name__ == "__main__":
    unittest.main()
