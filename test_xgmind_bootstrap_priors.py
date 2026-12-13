import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from build_xgmind_bootstrap_priors import load_bootstrap, build_priors, run as run_bootstrap, predict_xgmind_bootstrap


class XGMindBootstrapPriorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.csv_path = self.root / "bootstrap.csv"
        self.manifest_path = self.root / "manifest.json"
        self.alias_path = self.root / "aliases.json"
        self.rows = [
            {"league":"Premier League","team_source_name":"Alpha FC","valid_xg_matches_total":"12",
             "valid_xg_matches_last10":"10","xg_for_avg_last10":"1.25","xg_against_avg_last10":"0.85",
             "latest_xg_match_date":"2026-11-28"},
            {"league":"Premier League","team_source_name":"Beta FC","valid_xg_matches_total":"11",
             "valid_xg_matches_last10":"10","xg_for_avg_last10":"1.05","xg_against_avg_last10":"1.15",
             "latest_xg_match_date":"2026-11-27"},
        ]
        with self.csv_path.open("w",encoding="utf-8",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(self.rows[0]))
            writer.writeheader();writer.writerows(self.rows)
        digest=hashlib.sha256(self.csv_path.read_bytes()).hexdigest()
        manifest={
            "schema":"xgmind-team-state-bootstrap-v1","license":"CC BY 4.0",
            "source_snapshot_retrieved_utc":"2026-12-04T13:58:52Z",
            "source_raw_sha256":"a"*64,"bootstrap_csv_sha256":digest,
            "team_count":2,"teams_by_league":{"Premier League":2},
            "league_xg_baselines":{"source":"XG Mind public CC BY 4.0 archive",
                "retrieved_at_utc":"2026-12-13T12:07:14Z","source_sha256":"b"*64,
                "values":{league:{"avg_xg_home":1.5,"avg_xg_away":1.2} for league in ["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]}}
        }
        self.manifest_path.write_text(json.dumps(manifest),encoding="utf-8")
        self.alias_path.write_text(json.dumps({
            "schema":"team-alias-registry-v1",
            "aliases":{"Premier League":{"XG Mind":{"Alpha FC":"alpha","Beta FC":"beta"}}}
        }),encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_load_verifies_hash_license_and_exact_aliases(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        self.assertEqual(len(teams),2)
        self.assertEqual({r["canonical_team_key"] for r in teams},{"alpha","beta"})
        self.assertEqual(manifest["license"],"CC BY 4.0")

    def test_xgmind_predictor_uses_only_pre_cutoff_snapshots_and_source_baselines(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        registry=json.loads(self.alias_path.read_text(encoding="utf-8"))
        result=predict_xgmind_bootstrap(
            "Premier League","Alpha FC","Beta FC",teams,manifest,registry,
            "2026-12-13T13:00:00Z","2026-12-14T18:00:00Z"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["input_source"],"xgmind_bootstrap_last10")
        self.assertGreater(result["lambda_home"],0)
        self.assertGreater(result["lambda_away"],0)
        too_early=predict_xgmind_bootstrap(
            "Premier League","Alpha FC","Beta FC",teams,manifest,registry,
            "2026-12-13T12:00:00Z","2026-12-14T18:00:00Z"
        )
        self.assertIsNone(too_early)

    def test_builds_prior_features_only_after_snapshot_and_before_kickoff(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        fixtures=[{
            "match_key":"fixture-1","canonical_match_id":"match_1","league":"Premier League",
            "kickoff_utc":"2026-12-14T18:00:00Z",
            "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"
        }]
        priors=build_priors(fixtures,teams,manifest,input_cutoff_utc="2026-12-13T13:00:00Z")
        self.assertEqual(priors[0]["eligibility"],"ELIGIBLE_BOOTSTRAP_XG")
        self.assertEqual(priors[0]["home_prior_xg_for_avg10"],"1.250000")
        self.assertEqual(priors[0]["away_prior_xg_for_avg10"],"1.050000")
        self.assertEqual(priors[0]["home_xg_age_days"],16)

    def test_snapshot_after_kickoff_is_held(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        fixtures=[{"league":"Premier League","kickoff_utc":"2026-12-04T13:00:00Z",
                   "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"}]
        self.assertEqual(build_priors(fixtures,teams,manifest,input_cutoff_utc="2026-12-13T13:00:00Z")[0]["eligibility"],"INPUT_CUTOFF_NOT_PRE_KICKOFF")

    def test_unmatched_team_is_held(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        fixtures=[{"league":"Premier League","kickoff_utc":"2026-12-14T18:00:00Z",
                   "home_team_id":"premier_league:alpha","away_team_id":"premier_league:unknown"}]
        self.assertEqual(build_priors(fixtures,teams,manifest)[0]["eligibility"],"UNMATCHED_TEAM")

    def test_stale_team_history_is_held(self):
        teams,manifest=load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)
        teams[0]["latest_xg_match_date"]=__import__("datetime").date(2026,10,1)
        fixtures=[{"league":"Premier League","kickoff_utc":"2026-12-14T18:00:00Z",
                   "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"}]
        self.assertEqual(build_priors(fixtures,teams,manifest)[0]["eligibility"],"INSUFFICIENT_OR_STALE_XG")

    def test_checksum_mismatch_is_rejected(self):
        self.csv_path.write_text(self.csv_path.read_text()+"\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            load_bootstrap(self.csv_path,self.manifest_path,self.alias_path)

    def test_run_builds_prior_csv_from_real_bootstrap_and_normalized_fixture_schema(self):
        root=Path(__file__).parent
        teams, _ = load_bootstrap(
            root/"data/xgmind/bootstrap_team_state_2026-12-04.csv",
            root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json",
            root/"team_alias_registry_v64.json"
        )
        home=next(t for t in teams if t["team_source_name"]=="Arsenal")
        away=next(t for t in teams if t["team_source_name"]=="Aston Villa")
        fixtures=self.root/"normalized_fixtures.csv"
        with fixtures.open("w",encoding="utf-8",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=["match_key","canonical_match_id","league","kickoff_utc","home_team_id","away_team_id"])
            writer.writeheader()
            writer.writerow({
                "match_key":"fixture-arsenal-villa","canonical_match_id":"match-arsenal-villa",
                "league":"Premier League","kickoff_utc":"2026-12-14T18:00:00Z",
                "home_team_id":"premier_league:"+home["canonical_team_key"],
                "away_team_id":"premier_league:"+away["canonical_team_key"]
            })
        out=self.root/"bootstrap_output"
        summary=run_bootstrap(
            fixtures,out,
            root/"data/xgmind/bootstrap_team_state_2026-12-04.csv",
            root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json",
            root/"team_alias_registry_v64.json",45,"2026-12-13T13:00:00Z"
        )
        self.assertEqual(summary["fixture_count"],1)
        self.assertEqual(summary["eligibility_counts"],{"ELIGIBLE_BOOTSTRAP_XG":1})
        with (out/"prior_features.csv").open(encoding="utf-8",newline="") as handle:
            row=next(csv.DictReader(handle))
        self.assertEqual(row["eligibility"],"ELIGIBLE_BOOTSTRAP_XG")
        self.assertEqual(row["home_prior_valid_matches"],"10")

    def test_real_96_team_bootstrap_and_aliases_validate(self):
        root=Path(__file__).parent
        teams,manifest=load_bootstrap(
            root/"data/xgmind/bootstrap_team_state_2026-12-04.csv",
            root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json",
            root/"team_alias_registry_v64.json"
        )
        self.assertEqual(len(teams),96)
        self.assertEqual(manifest["team_count"],96)
        self.assertTrue(all(t["valid_xg_matches_last10"]==10 for t in teams))


if __name__ == "__main__":
    unittest.main()
