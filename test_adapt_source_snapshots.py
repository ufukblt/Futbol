import csv, json, tempfile, unittest
from pathlib import Path
from adapt_source_snapshots import build, match_key

class AdapterTests(unittest.TestCase):
    def test_builds_only_exact_reconciliation_links_and_preserves_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"data_snapshots"/"snap").mkdir(parents=True)
            (root/"espn_snapshots").mkdir()
            (root/"reconciliation_reports").mkdir()
            (root/"data_snapshots"/"snap"/"fixtures.csv").write_text(
                "date,time,home,away\n2026-12-12,16:00,Team A,Team B\n2026-12-19,16:00,Team C,Team D\n",encoding="utf-8")
            (root/"data_snapshots"/"snap"/"results.csv").write_text(
                "date,time,home,away,ft_home,ft_away,home_shots,home_target\n2026-12-01,18:00,Team E,Team F,1,0,10,4\n",encoding="utf-8")
            dm={"source":"open-matchday","created_at_utc":"2026-12-11T00:00:00Z","records":[
                {"league":"Premier League","dataset":"fixtures","status":"FETCHED","snapshot_dir":"snap","file":"fixtures.csv","sha256":"abc","retrieved_at_utc":"2026-12-11T00:00:00Z","url":"fixture-url"},
                {"league":"Premier League","dataset":"results","status":"FETCHED","snapshot_dir":"snap","file":"results.csv","sha256":"def","retrieved_at_utc":"2026-12-11T00:00:00Z","url":"result-url"}]}
            em={"source":"ESPN public site scoreboard API","created_at_utc":"2026-12-11T00:01:00Z"}
            rec={"schema":"fixture-reconciliation-v2","open_matchday_snapshot_status":"FRESH","espn_snapshot_status":"FRESH","created_at_utc":"2026-12-11T00:02:00Z",
                "espn_retrieved_at_utc":"2026-12-11T00:01:00Z","records":[
                    {"league":"Premier League","open_date":"2026-12-12","open_home":"Team A","open_away":"Team B","status":"MATCHED","espn_event_id":"ESPN1","espn_kickoff_utc":"2026-12-12T15:00:00Z","kickoff_delta_minutes":0}]}
            (root/"data_snapshots"/"latest.json").write_text(json.dumps(dm),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps(em),encoding="utf-8")
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps(rec),encoding="utf-8")
            out=root/"out"
            result=build(root,out)
            with open(out/"normalized_fixtures.csv",encoding="utf-8",newline="") as f:
                fixtures=list(csv.DictReader(f))
            self.assertEqual(len(fixtures),3)
            by_home={x["home_team"]:x for x in fixtures}
            self.assertEqual(by_home["Team A"]["espn_event_id"],"ESPN1")
            self.assertEqual(by_home["Team A"]["is_completed"],"false")
            self.assertEqual(by_home["Team E"]["is_completed"],"true")
            self.assertEqual(by_home["Team C"]["espn_event_id"],"")
            with open(out/"normalized_observations.csv",encoding="utf-8",newline="") as f:
                obs=list(csv.DictReader(f))
            self.assertFalse(any(x["field"]=="xg" for x in obs))
            self.assertTrue(any(x["field"]=="home_shots" and x["value"]=="10" for x in obs))
            self.assertTrue(any(x["field"]=="home_goals" and x["value"]=="1" for x in obs))
            self.assertEqual(result["espn_matched"],1)
            self.assertEqual(result["espn_reconciliation_eligible"],1)
            self.assertEqual(result["espn_not_reconciled"],2)

    def test_rejects_duplicate_fixture_rows_instead_of_overwriting(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"data_snapshots"/"snap").mkdir(parents=True)
            (root/"espn_snapshots").mkdir()
            (root/"reconciliation_reports").mkdir()
            (root/"data_snapshots"/"snap"/"fixtures.csv").write_text(
                "date,time,home,away\n2026-12-12,16:00,Team A,Team B\n2026-12-12,16:00,Team A,Team B\n",encoding="utf-8")
            (root/"data_snapshots"/"latest.json").write_text(json.dumps({"source":"open-matchday","records":[
                {"league":"Premier League","dataset":"fixtures","status":"FETCHED","snapshot_dir":"snap","file":"fixtures.csv","sha256":"x","retrieved_at_utc":"2026-12-11T00:00:00Z"}]}),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps({"source":"ESPN public site scoreboard API"}),encoding="utf-8")
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps({"schema":"fixture-reconciliation-v2","open_matchday_snapshot_status":"FRESH","espn_snapshot_status":"FRESH","records":[]}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"duplicate exact fixture key"):
                build(root,root/"out")

    def test_match_key_is_stable_and_league_scoped(self):
        self.assertEqual(match_key("Premier League","2026-12-12","A","B"),match_key("Premier League","2026-12-12","A","B"))
        self.assertNotEqual(match_key("Premier League","2026-12-12","A","B"),match_key("La Liga","2026-12-12","A","B"))

    def test_rejects_legacy_candidate_only_reconciliation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"data_snapshots").mkdir()
            (root/"espn_snapshots").mkdir()
            (root/"reconciliation_reports").mkdir()
            (root/"data_snapshots"/"latest.json").write_text(json.dumps({"source":"open-matchday"}),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps({"source":"ESPN public site scoreboard API"}),encoding="utf-8")
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps({"schema":"fixture-reconciliation-v2","open_matchday_snapshot_status":"FRESH","espn_snapshot_status":"FRESH","records":[]}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"freshness-aware"):
                build(root,root/"out")

    def test_rejects_stale_source_even_when_record_says_matched(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"data_snapshots"/"snap").mkdir(parents=True)
            (root/"espn_snapshots").mkdir()
            (root/"reconciliation_reports").mkdir()
            (root/"data_snapshots"/"snap"/"fixtures.csv").write_text("date,time,home,away\\n2026-12-12,16:00,Team A,Team B\\n",encoding="utf-8")
            (root/"data_snapshots"/"latest.json").write_text(json.dumps({"source":"open-matchday","records":[{"league":"Premier League","dataset":"fixtures","status":"FETCHED","snapshot_dir":"snap","file":"fixtures.csv","sha256":"a"*64,"retrieved_at_utc":"2026-12-12T22:00:00Z"}]}),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps({"source":"ESPN public site scoreboard API","created_at_utc":"2026-12-12T22:00:00Z"}),encoding="utf-8")
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps({"schema":"fixture-reconciliation-v2","open_matchday_snapshot_status":"STALE","espn_snapshot_status":"FRESH","records":[]}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"must be FRESH"):
                build(root,root/"out")

if __name__=="__main__":
    unittest.main()
