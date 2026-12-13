import hashlib, json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from evaluate_locked_forecasts import evaluate, canonical, score_grid

class XGEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,13,12,tzinfo=timezone.utc)
    def make_lock(self, root):
        grid=score_grid(1.2,.8)
        ranked=sorted(grid.items(),key=lambda x:x[1],reverse=True)[:3]
        pred={"lambda_home":1.2,"lambda_away":.8,
          "p_home":sum(v for (h,a),v in grid.items() if h>a),
          "p_draw":sum(v for (h,a),v in grid.items() if h==a),
          "p_away":sum(v for (h,a),v in grid.items() if h<a),
          "score":f"{ranked[0][0][0]}-{ranked[0][0][1]}","score_probability":ranked[0][1],
          "top3":[{"score":f"{h}-{a}","p":p} for (h,a),p in ranked]}
        record={"forecast_id":"fixture-1","source_event_id":"event-1","created_at_utc":self.now.isoformat(),
          "input_cutoff_utc":self.now.isoformat(),"kickoff_utc":(self.now+timedelta(days=1)).isoformat(),
          "locked_at_utc":self.now.isoformat(),"league":"Premier League","home":"A","away":"B",
          "predictions":{"xg":pred,"form":None,"harman50":None},
          "source_snapshot_ids":["snap1"],"data_quality":{}}
        record["record_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
        (Path(root)/"fixture-1.json").write_text(json.dumps(record),encoding="utf-8")
        return record
    def make_audit(self, root, lock):
        record={"forecast_id":lock["forecast_id"],"locked_record_sha256":lock["record_sha256"],
          "actual_result":{"home":1,"away":0,"source":"ESPN","source_event_id":"event-1",
            "source_snapshot_created_at_utc":(self.now+timedelta(days=1)).isoformat()},
          "audited_at_utc":(self.now+timedelta(days=2)).isoformat(),"note":"audit"}
        record["audit_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
        (Path(root)/"fixture-1.json").write_text(json.dumps(record),encoding="utf-8")
    def test_scores_verified_post_match_xg_lock(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            lock=self.make_lock(locks); self.make_audit(audits,lock)
            report=evaluate(locks,audits,now=self.now+timedelta(days=3),bootstrap_repetitions=100)
            self.assertEqual(report["status"],"READY_FOR_REVIEW",report["counts"])
            self.assertEqual(report["models"]["xg"]["matches"],1)
    def test_unscored_draft_waits_for_outcome(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            self.make_lock(locks)
            report=evaluate(locks,audits,now=self.now+timedelta(days=3))
            self.assertEqual(report["status"],"NO_ELIGIBLE_XG_OUTCOMES_YET")
            self.assertEqual(report["counts"]["awaiting_result_audit"],1)
    def test_tampered_lock_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            lock=self.make_lock(locks); self.make_audit(audits,lock)
            path=locks/"fixture-1.json"; obj=json.loads(path.read_text()); obj["home"]="tampered"
            path.write_text(json.dumps(obj))
            report=evaluate(locks,audits,now=self.now+timedelta(days=3))
            self.assertEqual(report["counts"]["lock_hash_fail"],1)
    def test_outcome_without_provenance_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            lock=self.make_lock(locks); self.make_audit(audits,lock)
            path=audits/"fixture-1.json"; obj=json.loads(path.read_text())
            del obj["actual_result"]["source_event_id"]; obj.pop("audit_sha256")
            obj["audit_sha256"]=hashlib.sha256(canonical(obj)).hexdigest()
            path.write_text(json.dumps(obj))
            report=evaluate(locks,audits,now=self.now+timedelta(days=3))
            self.assertEqual(report["counts"]["outcome_source_provenance_missing"],1)
    def test_outcome_snapshot_must_be_post_kickoff(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            lock=self.make_lock(locks); self.make_audit(audits,lock)
            path=audits/"fixture-1.json"; obj=json.loads(path.read_text())
            obj["actual_result"]["source_snapshot_created_at_utc"]=self.now.isoformat()
            obj.pop("audit_sha256"); obj["audit_sha256"]=hashlib.sha256(canonical(obj)).hexdigest()
            path.write_text(json.dumps(obj))
            report=evaluate(locks,audits,now=self.now+timedelta(days=3))
            self.assertEqual(report["counts"]["outcome_snapshot_not_post_kickoff"],1)
    def test_audit_before_kickoff_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            locks,audits=Path(d)/"locks",Path(d)/"audits"; locks.mkdir(); audits.mkdir()
            lock=self.make_lock(locks)
            record={"forecast_id":lock["forecast_id"],"locked_record_sha256":lock["record_sha256"],
              "actual_result":{"home":1,"away":0,"source":"ESPN","source_event_id":"event-1",
                "source_snapshot_created_at_utc":self.now.isoformat()},
              "audited_at_utc":(self.now+timedelta(hours=1)).isoformat(),"note":"audit"}
            record["audit_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
            (audits/"fixture-1.json").write_text(json.dumps(record))
            report=evaluate(locks,audits,now=self.now+timedelta(days=3))
            self.assertEqual(report["counts"]["audit_before_kickoff"],1)

if __name__=="__main__": unittest.main()
