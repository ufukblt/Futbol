import csv, json, tempfile, unittest
from pathlib import Path
from adapt_source_snapshots import build, match_key, canonical_fixture_identity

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
            dm={"source":"open-matchday","season":"2026/27","created_at_utc":"2026-12-11T00:00:00Z",
                "upstream_build_summary":{"generated_at_utc":"2026-12-11T00:00:00Z","freshness_status":"FRESH","sha256":"e"*64},
                "records":[
                {"league":"Premier League","dataset":"fixtures","status":"FETCHED","snapshot_dir":"snap","file":"fixtures.csv","sha256":"abc","retrieved_at_utc":"2026-12-11T00:00:00Z","url":"fixture-url",
                 "upstream_build_generated_at_utc":"2026-12-11T00:00:00Z","upstream_build_summary_sha256":"e"*64,
                 "upstream_build_freshness_status":"FRESH","upstream_latest_result_date":"2026-12-06"},
                {"league":"Premier League","dataset":"results","status":"FETCHED","snapshot_dir":"snap","file":"results.csv","sha256":"def","retrieved_at_utc":"2026-12-11T00:00:00Z","url":"result-url",
                 "upstream_build_generated_at_utc":"2026-12-11T00:00:00Z","upstream_build_summary_sha256":"e"*64,
                 "upstream_build_freshness_status":"FRESH","upstream_latest_result_date":"2026-12-06"}]}
            em={"source":"ESPN public site scoreboard API","created_at_utc":"2026-12-11T00:01:00Z",
                "records":[{"league":"Premier League","date":"20261212","status":"FETCHED",
                            "sha256":"c"*64,"url":"https://espn.test/scoreboard.json",
                            "retrieved_at_utc":"2026-12-11T00:01:00Z"}]}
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
            self.assertTrue(by_home["Team A"]["canonical_match_id"].startswith("match_"))
            self.assertEqual(by_home["Team A"]["season_id"],"2026/27")
            self.assertEqual(by_home["Team A"]["primary_source_content_updated_at_utc"],"2026-12-11T00:00:00Z")
            self.assertEqual(by_home["Team A"]["primary_source_content_sha256"],"e"*64)
            self.assertEqual(by_home["Team A"]["primary_source_content_freshness_status"],"FRESH")
            self.assertTrue(by_home["Team A"]["home_team_id"].startswith("premier_league:"))
            self.assertEqual(by_home["Team A"]["is_completed"],"false")
            self.assertEqual(by_home["Team E"]["is_completed"],"true")
            self.assertEqual(by_home["Team C"]["espn_event_id"],"")
            with open(out/"normalized_observations.csv",encoding="utf-8",newline="") as f:
                obs=list(csv.DictReader(f))
            self.assertFalse(any(x["field"]=="xg" for x in obs))
            self.assertTrue(any(x["field"]=="home_shots" and x["value"]=="10" for x in obs))
            self.assertTrue(any(x["field"]=="home_goals" and x["value"]=="1" for x in obs))
            home_goal=next(x for x in obs if x["field"]=="home_goals")
            self.assertEqual(home_goal["upstream_latest_result_date"],"2026-12-06")
            self.assertEqual(home_goal["upstream_build_freshness_status"],"FRESH")
            espn_event = next(x for x in obs if x["source"]=="espn" and x["field"]=="espn_event_id")
            self.assertEqual(espn_event["snapshot_sha256"],"c"*64)
            self.assertEqual(espn_event["source_url"],"https://espn.test/scoreboard.json")
            self.assertEqual(espn_event["data_status"],"UNVERIFIED")
            self.assertTrue(all(x["internal_row_id"] for x in obs))
            self.assertTrue(all(not x["source_record_id"] for x in obs))
            self.assertEqual(espn_event["source_event_id"], "ESPN1")
            self.assertTrue(all(x["captured_at_utc"] for x in obs))
            self.assertTrue(all(x["license_status"] for x in obs))
            self.assertTrue(all(x["validation_status"] for x in obs))
            self.assertTrue(all(x["event_at_utc"] for x in obs))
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
            (root/"data_snapshots"/"latest.json").write_text(json.dumps({"source":"open-matchday","season":"2026/27","records":[
                {"league":"Premier League","dataset":"fixtures","status":"FETCHED","snapshot_dir":"snap","file":"fixtures.csv","sha256":"x","retrieved_at_utc":"2026-12-11T00:00:00Z"}]}),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps({"source":"ESPN public site scoreboard API","created_at_utc":"2026-12-12T22:00:00Z"}),encoding="utf-8")
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps({"schema":"fixture-reconciliation-v2","open_matchday_snapshot_status":"FRESH","espn_snapshot_status":"FRESH","records":[]}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"duplicate exact fixture key"):
                build(root,root/"out")


    def test_canonical_fixture_identity_uses_season_kickoff_and_home_away(self):
        a = canonical_fixture_identity("Premier League", "2026/27",
            "2026-12-12T15:00:00Z", "Man Utd", "Arsenal")
        same = canonical_fixture_identity("Premier League", "2026/27",
            "2026-12-12T16:00:00+01:00", "Man Utd", "Arsenal")
        swapped = canonical_fixture_identity("Premier League", "2026/27",
            "2026-12-12T15:00:00Z", "Arsenal", "Man Utd")
        next_season = canonical_fixture_identity("Premier League", "2027/28",
            "2026-12-12T15:00:00Z", "Man Utd", "Arsenal")
        self.assertEqual(a[0], same[0])
        self.assertNotEqual(a[0], swapped[0])
        self.assertNotEqual(a[0], next_season[0])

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
            (root/"reconciliation_reports"/"latest.json").write_text(json.dumps({"schema":"fixture-reconciliation-v1","records":[]}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"freshness-aware"):
                build(root,root/"out")

    def test_rejects_stale_source_even_when_record_says_matched(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"data_snapshots"/"snap").mkdir(parents=True)
            (root/"espn_snapshots").mkdir()
            (root/"reconciliation_reports").mkdir()
            (root/"data_snapshots"/"snap"/"fixtures.csv").write_text(
                "date,time,home,away\\n2026-12-12,16:00,Team A,Team B\\n", encoding="utf-8")
            manifest={"source":"open-matchday","season":"2026/27",
                "created_at_utc":"2026-12-12T22:00:00Z",
                "records":[{"league":"Premier League","dataset":"fixtures","status":"FETCHED",
                    "snapshot_dir":"snap","file":"fixtures.csv","sha256":"a"*64,
                    "retrieved_at_utc":"2026-12-12T22:00:00Z"}]}
            (root/"data_snapshots"/"latest.json").write_text(json.dumps(manifest),encoding="utf-8")
            (root/"espn_snapshots"/"latest.json").write_text(json.dumps({
                "source":"ESPN public site scoreboard API","created_at_utc":"2026-12-12T22:00:00Z"
            }),encoding="utf-8")
            reconciliation={"schema":"fixture-reconciliation-v2",
                "open_matchday_snapshot_status":"STALE","espn_snapshot_status":"FRESH",
                "records":[]}
            (root/"reconciliation_reports"/"latest.json").write_text(
                json.dumps(reconciliation),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"must be FRESH"):
                build(root,root/"out")

if __name__=="__main__":
    unittest.main()
