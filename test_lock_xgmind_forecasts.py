import csv, hashlib, json, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from lock_xgmind_forecasts import lock_xgmind_forecasts

class XGMindLockTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,13,12,44,tzinfo=timezone.utc)
    def fixture(self, root, event_id="event-1", kickoff=None):
        kickoff=kickoff or self.now+timedelta(hours=2)
        stamp=lambda d:d.isoformat().replace("+00:00","Z")
        row={
          "fixture_id":"canonical-match-001","league":"Premier League","home_team":"Arsenal","away_team":"Chelsea",
          "home_team_id":"premier_league:arsenal","away_team_id":"premier_league:chelsea",
          "source_event_id":event_id,"kickoff_utc":stamp(kickoff),"input_cutoff_utc":stamp(self.now-timedelta(minutes=5)),
          "forecast_created_at_utc":stamp(self.now-timedelta(minutes=2)),
          "lambda_home":"1.2","lambda_away":"0.8","p_home":"0.453951","p_draw":"0.299972","p_away":"0.246077",
          "score":"1-0","score_probability":"0.162402",
          "top3":json.dumps([{"score":"1-0","p":0.162402},{"score":"0-0","p":0.135335},{"score":"1-1","p":0.129922}]),
          "home_xg_age_days":"15","away_xg_age_days":"15","home_prior_valid_matches":"10","away_prior_valid_matches":"10",
          "home_latest_xg_match_date":(kickoff.date()-timedelta(days=15)).isoformat(),
          "away_latest_xg_match_date":(kickoff.date()-timedelta(days=15)).isoformat(),
          "xg_source":"xgmind_public_archive_last10","source_snapshot_retrieved_utc":stamp(self.now-timedelta(days=8)),
          "source_sha256":"a"*64,"baseline_source_sha256":"a"*64,"license":"CC BY 4.0",
          "fixture_source_sha256":"b"*64,"fixture_source_retrieved_at_utc":stamp(self.now-timedelta(hours=1)),
          "forecast_status":"DRAFT_XG_ONLY_NOT_LOCKED"
        }
        fp=Path(root)/"xg_forecasts.csv"
        with fp.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(row));w.writeheader();w.writerow(row)
        manifest={"schema":"xgmind-xg-only-forecast-report-v1","forecast_count":1,
          "forecast_status":"DRAFT_XG_ONLY_NOT_LOCKED","model_ingestion_enabled":False}
        mp=Path(root)/"forecast_manifest.json";mp.write_text(json.dumps(manifest))
        rec={"schema":"fixture-reconciliation-v2","created_at_utc":stamp(self.now-timedelta(minutes=4)),
          "espn_snapshot_status":"FRESH","open_matchday_snapshot_status":"FRESH",
          "records":[{"status":"MATCHED","espn_event_id":event_id,"league":"Premier League",
            "open_home":"Arsenal","open_away":"Chelsea","espn_kickoff_utc":stamp(kickoff)}]}
        rp=Path(root)/"reconciliation.json";rp.write_text(json.dumps(rec))
        espn={"created_at_utc":stamp(self.now-timedelta(minutes=4)),"events":[
          {"event_id":event_id,"league":"Premier League","kickoff_utc":stamp(kickoff),
           "completed":False,"status_state":"pre"}]}
        ep=Path(root)/"espn.json";ep.write_text(json.dumps(esp))
        return fp,mp,rp,ep
    def test_creates_only_exact_future_xg_lock(self):
        with tempfile.TemporaryDirectory() as d:
            fp,mp,rp,ep=self.fixture(d)
            result=lock_xgmind_forecasts(fp,mp,rp,ep,Path(d)/"locks",now=self.now)
            self.assertEqual(result["created"],1)
            lock=json.loads(next((Path(d)/"locks").glob("*.json")).read_text())
            self.assertIsNone(lock["predictions"]["form"])
            self.assertIsNotNone(lock["predictions"]["xg"])
            self.assertIsNone(lock["predictions"]["harman50"])
            self.assertEqual(lock["source_event_id"],"event-1")
    def test_rejects_missing_exact_event_id(self):
        with tempfile.TemporaryDirectory() as d:
            fp,mp,rp,ep=self.fixture(d,event_id="")
            result=lock_xgmind_forecasts(fp,mp,rp,ep,Path(d)/"locks",now=self.now)
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"NO_EXACT_ESPN_EVENT_ID")
    def test_rejects_kickoff_already_passed(self):
        with tempfile.TemporaryDirectory() as d:
            fp,mp,rp,ep=self.fixture(d,kickoff=self.now-timedelta(minutes=1))
            result=lock_xgmind_forecasts(fp,mp,rp,ep,Path(d)/"locks",now=self.now)
            self.assertEqual(result["created"],0)
    def test_rejects_fixture_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            fp,mp,rp,ep=self.fixture(d)
            obj=json.loads(rp.read_text());obj["records"][0]["open_away"]="Tottenham";rp.write_text(json.dumps(obj))
            result=lock_xgmind_forecasts(fp,mp,rp,ep,Path(d)/"locks",now=self.now)
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"EXACT_FIXTURE_IDENTITY_MISMATCH")
    def test_rejects_stale_forecast_creation(self):
        with tempfile.TemporaryDirectory() as d:
            fp,mp,rp,ep=self.fixture(d)
            rows=list(csv.DictReader(fp.open()));rows[0]["forecast_created_at_utc"]=(self.now-timedelta(days=2)).isoformat()
            with fp.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            result=lock_xgmind_forecasts(fp,mp,rp,ep,Path(d)/"locks",now=self.now)
            self.assertEqual(result["created"],0)
            self.assertEqual(result["skipped_records"][0]["reason"],"STALE_FORECAST_GENERATION")

if __name__=="__main__": unittest.main()
