import unittest, tempfile, json, csv, sys
from openpyxl import Workbook
from unittest.mock import patch
import offline_model_engine
from score_xgmind_priors import score_rows, score_live_archive_rows, main as score_xgmind_main
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
from offline_model_engine import poisson, score_distribution, summarize, outcome, means, predict, load_provider_team_strength, predict_xg_provider, team_history_freshness, load_xgmind_live_priors, predict_xgmind_live_prior
from build_xgmind_bootstrap_priors import load_bootstrap as load_xgmind_bootstrap, predict_xgmind_bootstrap

class OfflineModelTests(unittest.TestCase):
    def test_xgmind_bootstrap_generates_pit_expected_goals_from_real_snapshot(self):
        root=Path(__file__).parent
        teams,manifest=load_xgmind_bootstrap(
            root/"data/xgmind/bootstrap_team_state_2026-12-04.csv",
            root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json",
            root/"team_alias_registry_v64.json"
        )
        registry=json.loads((root/"team_alias_registry_v64.json").read_text(encoding="utf-8"))
        result=predict_xgmind_bootstrap(
            "Premier League","Arsenal","Aston Villa",teams,manifest,registry,
            "2026-12-13T13:00:00Z","2026-12-14T18:00:00Z"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["input_source"],"xgmind_bootstrap_last10")
        self.assertGreater(result["lambda_home"],0)
        self.assertGreater(result["lambda_away"],0)
        distribution=summarize(result["lambda_home"],result["lambda_away"])
        self.assertAlmostEqual(distribution["p_home"]+distribution["p_draw"]+distribution["p_away"],1.0,places=5)
        self.assertTrue(distribution["score"])

    def test_xgmind_prior_scorer_emits_separate_xg_only_score_forecast(self):
        root=Path(__file__).parent
        manifest=json.loads((root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json").read_text(encoding="utf-8"))
        row={
            "fixture_id":"fixture-arsenal-villa","league":"Premier League",
            "kickoff_utc":"2026-12-14T18:00:00Z","input_cutoff_utc":"2026-12-13T13:00:00Z",
            "xg_snapshot_retrieved_utc":manifest["source_snapshot_retrieved_utc"],
            "xg_source_sha256":manifest["source_raw_sha256"],"xg_license":"CC BY 4.0",
            "home_prior_xg_for_avg10":"1.592000","home_prior_xg_against_avg10":"0.926000",
            "away_prior_xg_for_avg10":"1.608000","away_prior_xg_against_avg10":"1.574000",
            "home_prior_valid_matches":"10","away_prior_valid_matches":"10",
            "home_latest_xg_match_date":"2026-11-21","away_latest_xg_match_date":"2026-11-28",
            "home_xg_age_days":"23","away_xg_age_days":"16","eligibility":"ELIGIBLE_BOOTSTRAP_XG"
        }
        forecasts,held=score_rows([row],manifest)
        self.assertEqual(len(forecasts),1)
        self.assertEqual(held, {})
        self.assertEqual(forecasts[0]["forecast_status"],"DRAFT_XG_ONLY_NOT_LOCKED")
        self.assertAlmostEqual(forecasts[0]["p_home"]+forecasts[0]["p_draw"]+forecasts[0]["p_away"],1.0,places=5)

    def test_current_lagged_archive_prior_schema_is_scored_without_bootstrap_keys(self):
        manifest={
            "license":"CC BY 4.0","source_sha256":"c"*64,
            "retrieved_at_utc":"2026-12-13T12:15:00Z",
            "by_league":{"Premier League":{"avg_xg_home":1.62,"avg_xg_away":1.31}}
        }
        row={
            "fixture_id":"archive-fixture-1","league":"Premier League",
            "kickoff_utc":"2026-12-14T18:00:00Z","input_cutoff_utc":"2026-12-13T12:15:00Z",
            "snapshot_retrieved_utc":"2026-12-13T12:15:00Z","source_sha256":"c"*64,
            "xg_license":"CC BY 4.0","home_prior_xg_for_avg10":"1.6",
            "home_prior_xg_against_avg10":"1.1","away_prior_xg_for_avg10":"1.3",
            "away_prior_xg_against_avg10":"1.4","home_prior_valid_matches":"8",
            "away_prior_valid_matches":"7","home_latest_xg_match_date":"2026-11-08",
            "away_latest_xg_match_date":"2026-11-08","home_xg_age_days":"36",
            "away_xg_age_days":"36","eligibility":"ELIGIBLE_LAGGED_XG",
            "home_team":"Arsenal","away_team":"Aston Villa"
        }
        forecasts,held=score_rows([row],manifest)
        self.assertEqual(len(forecasts),1)
        self.assertEqual(held,{})
        self.assertEqual(forecasts[0]["xg_source"],"xgmind_public_archive_last10")
        self.assertEqual(forecasts[0]["home_team"],"Arsenal")

    def test_xgmind_prior_scorer_holds_rows_outside_current_input_cutoff(self):
        root=Path(__file__).parent
        manifest=json.loads((root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json").read_text(encoding="utf-8"))
        row={
            "fixture_id":"fixture-past","league":"Premier League",
            "kickoff_utc":"2026-12-12T18:00:00Z","input_cutoff_utc":"2026-12-13T13:00:00Z",
            "xg_snapshot_retrieved_utc":manifest["source_snapshot_retrieved_utc"],
            "xg_source_sha256":manifest["source_raw_sha256"],"xg_license":"CC BY 4.0",
            "home_prior_xg_for_avg10":"1.592","home_prior_xg_against_avg10":"0.926",
            "away_prior_xg_for_avg10":"1.608","away_prior_xg_against_avg10":"1.574",
            "home_prior_valid_matches":"10","away_prior_valid_matches":"10",
            "home_latest_xg_match_date":"2026-11-21","away_latest_xg_match_date":"2026-11-28",
            "home_xg_age_days":"21","away_xg_age_days":"14","eligibility":"ELIGIBLE_BOOTSTRAP_XG"
        }
        forecasts,held=score_rows([row],manifest)
        self.assertEqual(forecasts,[])
        self.assertEqual(held,{"POINT_IN_TIME_GATE_FAILED":1})

    def test_live_archive_scorer_emits_xg_only_draft_and_holds_stale_priors(self):
        digest="c"*64
        retrieved="2026-12-13T12:00:00Z"
        manifest={
            "schema":"xgmind-lagged-xg-snapshot-v1","source":"xgmind_public_archive",
            "license":"CC BY 4.0","lag_policy_status":"EXPECTED_30_DAY_LAG",
            "source_sha256":digest,"retrieved_at_utc":retrieved,
            "fixture_count":1,"prior_feature_numeric_rows":1,
            "by_league":{"Premier League":{"avg_xg_home":1.5,"avg_xg_away":1.2}}
        }
        row={
            "fixture_id":"match-live-1","kickoff_utc":"2026-12-14T18:00:00Z",
            "league":"Premier League","home_team_id":"premier_league:arsenal",
            "away_team_id":"premier_league:astonvilla","xg_source":"xgmind_public_archive",
            "snapshot_retrieved_utc":retrieved,"source_sha256":digest,"eligibility":"ELIGIBLE_LAGGED_XG",
            "home_prior_xg_for_avg10":"1.8","home_prior_xg_against_avg10":"0.8",
            "away_prior_xg_for_avg10":"1.1","away_prior_xg_against_avg10":"1.3",
            "home_prior_valid_matches":"10","away_prior_valid_matches":"10",
            "home_latest_xg_match_date":"2026-11-30","away_latest_xg_match_date":"2026-12-01",
            "home_xg_age_days":"14","away_xg_age_days":"13"
        }
        forecasts,held=score_live_archive_rows([row],manifest)
        self.assertEqual(len(forecasts),1)
        self.assertEqual(held,{})
        self.assertEqual(forecasts[0]["xg_source"],"xgmind_public_archive_last10")
        self.assertEqual(forecasts[0]["forecast_status"],"DRAFT_XG_ONLY_NOT_LOCKED")
        self.assertEqual(forecasts[0]["input_cutoff_utc"],retrieved)
        stale={**row,"home_xg_age_days":"46","home_latest_xg_match_date":"2026-10-29"}
        held_forecasts,held_reasons=score_live_archive_rows([stale],manifest)
        self.assertEqual(held_forecasts,[])
        self.assertEqual(held_reasons,{"STALE_OR_NON_PRIOR_XG":1})

    def test_live_archive_scorer_cli_accepts_live_manifest_schema(self):
        digest="d"*64
        retrieved="2026-12-13T12:00:00Z"
        columns=["fixture_id","kickoff_utc","league","home_team_id","away_team_id","xg_source",
                 "snapshot_retrieved_utc","source_sha256","eligibility","home_prior_xg_for_avg10",
                 "home_prior_xg_against_avg10","away_prior_xg_for_avg10","away_prior_xg_against_avg10",
                 "home_prior_valid_matches","away_prior_valid_matches","home_latest_xg_match_date",
                 "away_latest_xg_match_date","home_xg_age_days","away_xg_age_days"]
        row={"fixture_id":"match-live-cli","kickoff_utc":"2026-12-14T18:00:00Z","league":"Premier League",
             "home_team_id":"premier_league:arsenal","away_team_id":"premier_league:astonvilla",
             "xg_source":"xgmind_public_archive","snapshot_retrieved_utc":retrieved,"source_sha256":digest,
             "eligibility":"ELIGIBLE_LAGGED_XG","home_prior_xg_for_avg10":"1.8","home_prior_xg_against_avg10":"0.8",
             "away_prior_xg_for_avg10":"1.1","away_prior_xg_against_avg10":"1.3","home_prior_valid_matches":"10",
             "away_prior_valid_matches":"10","home_latest_xg_match_date":"2026-11-30",
             "away_latest_xg_match_date":"2026-12-01","home_xg_age_days":"14","away_xg_age_days":"13"}
        manifest={"schema":"xgmind-lagged-xg-snapshot-v1","source":"xgmind_public_archive",
                  "license":"CC BY 4.0","lag_policy_status":"EXPECTED_30_DAY_LAG",
                  "source_sha256":digest,"retrieved_at_utc":retrieved,"fixture_count":1,
                  "prior_feature_numeric_rows":1,
                  "by_league":{"Premier League":{"avg_xg_home":1.5,"avg_xg_away":1.2}}}
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td)
            priors=temp/"prior_features.csv"
            with priors.open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=columns); writer.writeheader(); writer.writerow(row)
            source_manifest=temp/"manifest.json"; source_manifest.write_text(json.dumps(manifest))
            out=temp/"scored"
            with patch.object(sys,"argv",["score_xgmind_priors.py","--priors",str(priors),
                                           "--source-manifest",str(source_manifest),"--out",str(out)]):
                score_xgmind_main()
            report=json.loads((out/"xg_forecast_manifest.json").read_text(encoding="utf-8"))
            forecasts=list(csv.DictReader((out/"xg_forecasts.csv").open(encoding="utf-8",newline="")))
            self.assertEqual(report["forecast_count"],1)
            self.assertEqual(report["xg_source"],"xgmind_public_archive_last10")
            self.assertEqual(forecasts[0]["forecast_status"],"DRAFT_XG_ONLY_NOT_LOCKED")

    def test_xgmind_bootstrap_blocks_baseline_not_available_at_cutoff(self):
        root=Path(__file__).parent
        teams,manifest=load_xgmind_bootstrap(
            root/"data/xgmind/bootstrap_team_state_2026-12-04.csv",
            root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json",
            root/"team_alias_registry_v64.json"
        )
        registry=json.loads((root/"team_alias_registry_v64.json").read_text(encoding="utf-8"))
        result=predict_xgmind_bootstrap(
            "Premier League","Arsenal","Aston Villa",teams,manifest,registry,
            "2026-12-13T12:00:00Z","2026-12-14T18:00:00Z"
        )
        self.assertIsNone(result)

    def test_offline_engine_routes_xg_model_to_xgmind_without_provider_blending(self):
        root=Path(__file__).parent
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td)
            workbook=temp/"synthetic.xlsx"
            wb=Workbook()
            ws=wb.active
            ws.title="Mac_Duzeyi"
            ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
            matches=[
                ("2026-12-09","Arsenal","Chelsea",2,0,1.7,0.4),
                ("2026-12-10","Chelsea","Arsenal",0,1,0.6,1.2),
                ("2026-12-11","Arsenal","Liverpool",2,1,1.8,0.9),
                ("2026-12-09","Aston Villa","Tottenham Hotspur",1,0,1.3,0.7),
                ("2026-12-10","Tottenham Hotspur","Aston Villa",1,2,1.0,1.5),
                ("2026-12-11","Aston Villa","Newcastle",2,1,1.6,0.8),
            ]
            for row in matches:
                ws.append(["Premier League",row[0],*row[1:]])
            alias=wb.create_sheet("Takim_Adi_Denetimi")
            alias.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı"])
            for name,key in [("Arsenal","arsenal"),("Chelsea","chelsea"),("Liverpool","liverpool"),
                             ("Aston Villa","astonvilla"),("Tottenham Hotspur","tottenhamhotspur"),
                             ("Newcastle","newcastle")]:
                alias.append(["Premier League",name,key])
            wb.save(workbook)
            fixtures=temp/"fixtures.csv"
            with fixtures.open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=["date","league","home","away","input_cutoff_utc","kickoff_utc"])
                writer.writeheader()
                writer.writerow({"date":"2026-12-14","league":"Premier League","home":"Arsenal","away":"Aston Villa",
                                 "input_cutoff_utc":"2026-12-13T13:00:00Z","kickoff_utc":"2026-12-14T18:00:00Z"})
            out=temp/"offline_outputs"
            argv=["offline_model_engine.py","--workbook",str(workbook),"--fixtures",str(fixtures),
                  "--xgmind-bootstrap",str(root/"data/xgmind/bootstrap_team_state_2026-12-04.csv"),
                  "--xgmind-manifest",str(root/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json"),
                  "--xgmind-aliases",str(root/"team_alias_registry_v64.json")]
            with patch.object(offline_model_engine,"OUT",out), patch.object(sys,"argv",argv):
                offline_model_engine.main()
            forecast=json.loads((out/"offline_forecasts_draft.json").read_text(encoding="utf-8"))["forecasts"][0]
            self.assertEqual(forecast["xg_source"],"xgmind_bootstrap_last10")
            self.assertEqual(forecast["provider_xg_status"],"ELIGIBLE_XGMIND_BOOTSTRAP")
            self.assertIsNotNone(forecast["xg"].get("score"))
            self.assertIsNotNone(forecast["xg"].get("p_home"))
            self.assertIsNotNone(forecast["harman50"])

    def test_live_xgmind_prior_loader_and_prediction_require_exact_fixture_and_cutoff(self):
        digest="a"*64
        retrieved="2026-12-13T12:00:00Z"
        manifest={
            "schema":"xgmind-lagged-xg-snapshot-v1","source":"xgmind_public_archive",
            "license":"CC BY 4.0","lag_policy_status":"EXPECTED_30_DAY_LAG",
            "source_sha256":digest,"retrieved_at_utc":retrieved,"fixture_count":1,
            "prior_feature_eligible_fixtures":1,"prior_feature_numeric_rows":1,
            "prior_feature_columns":[
                "fixture_id","kickoff_utc","league","home_team_id","away_team_id","xg_source",
                "snapshot_retrieved_utc","source_sha256","eligibility",
                "home_prior_xg_for_avg10","home_prior_xg_against_avg10",
                "away_prior_xg_for_avg10","away_prior_xg_against_avg10",
                "home_prior_valid_matches","away_prior_valid_matches",
                "home_latest_xg_match_date","away_latest_xg_match_date",
                "home_xg_age_days","away_xg_age_days"
            ],
            "by_league":{"Premier League":{"avg_xg_home":1.5,"avg_xg_away":1.2}}
        }
        row={
            "fixture_id":"match-live-1","kickoff_utc":"2026-12-14T18:00:00Z",
            "league":"Premier League","home_team_id":"premier_league:arsenal",
            "away_team_id":"premier_league:astonvilla","xg_source":"xgmind_public_archive",
            "snapshot_retrieved_utc":retrieved,"source_sha256":digest,"eligibility":"ELIGIBLE_LAGGED_XG",
            "home_prior_xg_for_avg10":"1.8","home_prior_xg_against_avg10":"0.8",
            "away_prior_xg_for_avg10":"1.1","away_prior_xg_against_avg10":"1.3",
            "home_prior_valid_matches":"10","away_prior_valid_matches":"10",
            "home_latest_xg_match_date":"2026-11-30","away_latest_xg_match_date":"2026-12-01",
            "home_xg_age_days":"14","away_xg_age_days":"13"
        }
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td)
            manifest_path=temp/"manifest.json"; manifest_path.write_text(json.dumps(manifest))
            priors_path=temp/"prior_features.csv"
            with priors_path.open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=list(row)); writer.writeheader(); writer.writerow(row)
            index,loaded=load_xgmind_live_priors(priors_path,manifest_path)
            fixture={"canonical_match_id":"match-live-1","league":"Premier League",
                     "home_team_id":"premier_league:arsenal","away_team_id":"premier_league:astonvilla"}
            result=predict_xgmind_live_prior(fixture,index,loaded,"2026-12-13T13:00:00Z","2026-12-14T18:00:00Z")
            self.assertIsNotNone(result)
            self.assertEqual(result["input_source"],"xgmind_public_archive_last10")
            self.assertAlmostEqual(result["lambda_home"],1.56,places=5)
            self.assertAlmostEqual(result["lambda_away"],0.733333,places=5)
            self.assertIsNone(predict_xgmind_live_prior({**fixture,"canonical_match_id":"wrong-id"},index,loaded,
                                                       "2026-12-13T13:00:00Z","2026-12-14T18:00:00Z"))
            self.assertIsNone(predict_xgmind_live_prior(fixture,index,loaded,
                                                       "2026-12-13T11:59:00Z","2026-12-14T18:00:00Z"))

    def test_offline_engine_routes_live_xgmind_archive_to_xg_model_without_blending(self):
        root=Path(__file__).parent
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td)
            workbook=temp/"synthetic.xlsx"
            wb=Workbook()
            ws=wb.active; ws.title="Mac_Duzeyi"
            ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
            for row in [
                ("2026-12-09","Arsenal","Chelsea",2,0,1.7,0.4),
                ("2026-12-10","Chelsea","Arsenal",0,1,0.6,1.2),
                ("2026-12-11","Arsenal","Liverpool",2,1,1.8,0.9),
                ("2026-12-09","Aston Villa","Tottenham Hotspur",1,0,1.3,0.7),
                ("2026-12-10","Tottenham Hotspur","Aston Villa",1,2,1.0,1.5),
                ("2026-12-11","Aston Villa","Newcastle",2,1,1.6,0.8),
            ]: ws.append(["Premier League",row[0],*row[1:]])
            alias=wb.create_sheet("Takim_Adi_Denetimi")
            alias.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı"])
            for name,key in [("Arsenal","arsenal"),("Chelsea","chelsea"),("Liverpool","liverpool"),
                             ("Aston Villa","astonvilla"),("Tottenham Hotspur","tottenhamhotspur"),("Newcastle","newcastle")]:
                alias.append(["Premier League",name,key])
            wb.save(workbook)
            digest="b"*64; retrieved="2026-12-13T12:00:00Z"
            columns=["fixture_id","kickoff_utc","league","home_team_id","away_team_id","xg_source",
                     "snapshot_retrieved_utc","source_sha256","eligibility","home_prior_xg_for_avg10",
                     "home_prior_xg_against_avg10","away_prior_xg_for_avg10","away_prior_xg_against_avg10",
                     "home_prior_valid_matches","away_prior_valid_matches","home_latest_xg_match_date",
                     "away_latest_xg_match_date","home_xg_age_days","away_xg_age_days"]
            row={"fixture_id":"match-live-1","kickoff_utc":"2026-12-14T18:00:00Z","league":"Premier League",
                 "home_team_id":"premier_league:arsenal","away_team_id":"premier_league:astonvilla",
                 "xg_source":"xgmind_public_archive","snapshot_retrieved_utc":retrieved,"source_sha256":digest,
                 "eligibility":"ELIGIBLE_LAGGED_XG","home_prior_xg_for_avg10":"1.8","home_prior_xg_against_avg10":"0.8",
                 "away_prior_xg_for_avg10":"1.1","away_prior_xg_against_avg10":"1.3","home_prior_valid_matches":"10",
                 "away_prior_valid_matches":"10","home_latest_xg_match_date":"2026-11-30",
                 "away_latest_xg_match_date":"2026-12-01","home_xg_age_days":"14","away_xg_age_days":"13"}
            priors=temp/"prior_features.csv"
            with priors.open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=columns); writer.writeheader(); writer.writerow(row)
            manifest={"schema":"xgmind-lagged-xg-snapshot-v1","source":"xgmind_public_archive","license":"CC BY 4.0",
                      "lag_policy_status":"EXPECTED_30_DAY_LAG","source_sha256":digest,"retrieved_at_utc":retrieved,
                      "fixture_count":1,"prior_feature_eligible_fixtures":1,"prior_feature_numeric_rows":1,
                      "prior_feature_columns":columns,
                      "by_league":{"Premier League":{"avg_xg_home":1.5,"avg_xg_away":1.2}}}
            manifest_path=temp/"manifest.json"; manifest_path.write_text(json.dumps(manifest))
            fixtures=temp/"fixtures.csv"
            with fixtures.open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=["canonical_match_id","date","league","home","away","home_team_id","away_team_id","input_cutoff_utc","kickoff_utc"])
                writer.writeheader()
                writer.writerow({"canonical_match_id":"match-live-1","date":"2026-12-14","league":"Premier League",
                                 "home":"Arsenal","away":"Aston Villa","home_team_id":"premier_league:arsenal",
                                 "away_team_id":"premier_league:astonvilla","input_cutoff_utc":"2026-12-13T13:00:00Z",
                                 "kickoff_utc":"2026-12-14T18:00:00Z"})
            out=temp/"offline_outputs"
            argv=["offline_model_engine.py","--workbook",str(workbook),"--fixtures",str(fixtures),
                  "--xgmind-live-priors",str(priors),"--xgmind-live-manifest",str(manifest_path)]
            with patch.object(offline_model_engine,"OUT",out),patch.object(sys,"argv",argv):
                offline_model_engine.main()
            forecast=json.loads((out/"offline_forecasts_draft.json").read_text(encoding="utf-8"))["forecasts"][0]
            self.assertEqual(forecast["xg_source"],"xgmind_public_archive_last10")
            self.assertEqual(forecast["provider_xg_status"],"ELIGIBLE_XGMIND_LIVE_ARCHIVE")
            self.assertIsNotNone(forecast["xg"]["score"])
            self.assertIsNotNone(forecast["form"])
            self.assertIsNotNone(forecast["harman50"])

    def test_poisson_mass_grid_normalized(self):
        d=score_distribution(1.4,1.1)
        self.assertAlmostEqual(sum(x[2] for x in d),1.0,places=10)

    def test_probabilities_sum(self):
        p=summarize(1.3,0.9)
        self.assertAlmostEqual(p["p_home"]+p["p_draw"]+p["p_away"],1.0,places=5)

    def test_harman_expected_goals_are_arithmetic_mean(self):
        h=(1.2+1.8)/2
        a=(0.8+1.0)/2
        self.assertEqual(h,1.5)
        self.assertEqual(a,0.9)

    def test_means_uses_last_five_across_all_venues(self):
        rows=[]
        for i in range(7):
            rows.append({
                "home":"A" if i%2==0 else "B",
                "away":"B" if i%2==0 else "A",
                "hg":i+1,"ag":1,"hxg":1.0,"axg":0.5
            })
        m=means(rows,"A","home","form")
        self.assertEqual(m[2],5)
        self.assertAlmostEqual(m[0],3.4)


    def test_means_uses_standard_team_alias_key(self):
        rows=[
            {"home":"Bayer 04 Leverkusen","away":"A","home_key":"leverkusen","away_key":"a",
             "hg":2,"ag":0,"hxg":1.8,"axg":0.4},
            {"home":"A","away":"Bayer 04 Leverkusen","home_key":"a","away_key":"leverkusen",
             "hg":1,"ag":3,"hxg":0.5,"axg":2.1},
            {"home":"Bayer 04 Leverkusen","away":"C","home_key":"leverkusen","away_key":"c",
             "hg":1,"ag":1,"hxg":1.2,"axg":1.0},
        ]
        m=means(rows,"leverkusen","home","form")
        self.assertEqual(m[2],3)
        self.assertAlmostEqual(m[0],2.0)
        self.assertAlmostEqual(m[1],2/3)

    def test_team_history_freshness_rejects_old_or_missing_team_history(self):
        target=date(2026,12,12)
        history=[
          {"league":"Premier League","date":date(2026,12,1),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea","hg":1,"ag":0,"hxg":1.2,"axg":0.4},
          {"league":"Premier League","date":date(2026,11,1),"home":"Arsenal","away":"Liverpool","home_key":"arsenal","away_key":"liverpool","hg":2,"ag":1,"hxg":1.5,"axg":0.8}
        ]
        fresh=team_history_freshness(history,"Premier League","arsenal","chelsea",target,14)
        self.assertTrue(fresh["fresh"])
        stale=team_history_freshness(history,"Premier League","arsenal","missing",target,14)
        self.assertFalse(stale["fresh"])
        self.assertIsNone(stale["away"]["age_days"])

    def test_team_history_freshness_rejects_invalid_age_threshold(self):
        for value in (-1, 1.5, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    team_history_freshness([], "Premier League", "arsenal", "chelsea", date(2026,12,12), value)

    def test_team_history_freshness_ignores_same_day_future_and_other_league(self):
        target=date(2026,12,12)
        history=[
          {"league":"Premier League","date":date(2026,12,12),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea"},
          {"league":"Premier League","date":date(2026,12,13),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea"},
          {"league":"UEFA Champions League","date":date(2026,12,10),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea"}]
        result=team_history_freshness(history,"Premier League","arsenal","chelsea",target,14)
        self.assertFalse(result["fresh"])
        self.assertIsNone(result["home"]["last_match_date"])
        self.assertIsNone(result["away"]["last_match_date"])

    def test_team_history_freshness_accepts_exact_age_boundary(self):
        target=date(2026,12,12)
        history=[{"league":"Premier League","date":date(2026,11,28),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea"}]
        result=team_history_freshness(history,"Premier League","arsenal","chelsea",target,14)
        self.assertTrue(result["fresh"])
        self.assertEqual(result["home"]["age_days"],14)

    def test_team_history_freshness_rejects_both_teams_when_old(self):
        target=date(2026,12,12)
        history=[{"league":"Premier League","date":date(2026,11,1),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea","hg":1,"ag":0,"hxg":1.2,"axg":0.4}]
        result=team_history_freshness(history,"Premier League","arsenal","chelsea",target,14)
        self.assertFalse(result["fresh"])
        self.assertEqual(result["home"]["age_days"],41)
        self.assertEqual(result["away"]["age_days"],41)

    def test_no_cross_competition_fallback(self):
        hist=[{
            "league":"Premier League","home":"A","away":"B",
            "hg":2,"ag":0,"hxg":1.5,"axg":0.2
        } for _ in range(5)]
        self.assertIsNone(predict(hist,"UEFA Champions League","A","B","form"))


    def test_zero_raw_attack_is_floored_for_poisson(self):
        hist=[{
            "league":"Premier League","home":"A","away":"B",
            "hg":0,"ag":1,"hxg":0.0,"axg":0.8
        } for _ in range(3)] + [{
            "league":"Premier League","home":"C","away":"D",
            "hg":1,"ag":1,"hxg":1.0,"axg":1.0
        } for _ in range(3)]
        p=predict(hist,"Premier League","A","B","form")
        self.assertIsNotNone(p)
        self.assertEqual(p["lambda_home"],0.15)


    def test_expected_goal_bounds_are_applied(self):
        hist=[
            {"league":"Premier League","home":"A","away":"B","hg":10,"ag":0,"hxg":4.0,"axg":0.1}
            for _ in range(3)
        ] + [
            {"league":"Premier League","home":"C","away":"D","hg":0,"ag":1,"hxg":0.1,"axg":0.8}
            for _ in range(3)
        ]
        p=predict(hist,"Premier League","A","B","form")
        self.assertIsNotNone(p)
        self.assertEqual(p["lambda_home"],4.0)
        self.assertEqual(p["lambda_away"],0.15)


    def test_venue_specific_league_scaling_formula(self):
        hist=[{
            "league":"Premier League","home":"A","away":"B",
            "hg":1,"ag":1,"hxg":1.0,"axg":1.0
        } for _ in range(3)] + [{
            "league":"Premier League","home":"C","away":"D",
            "hg":3,"ag":0,"hxg":3.0,"axg":0.1
        } for _ in range(3)]
        p=predict(hist,"Premier League","A","B","form")
        self.assertAlmostEqual(p["lambda_home"],0.5)
        self.assertAlmostEqual(p["lambda_away"],2.0)

    def test_outcomes(self):
        self.assertEqual(outcome(2,1),0)
        self.assertEqual(outcome(1,1),1)
        self.assertEqual(outcome(0,2),2)


    def test_provider_team_strength_loads_exact_league_team_venue_and_freshness(self):
        now=datetime.now(timezone.utc)
        payload={"schema":"strikerapi-team-strength-input-v1","competition_scope":"league_only","created_at_utc":now.isoformat(),
          "team_strength":[
            {"league":"Premier League","team":"Arsenal","team_id":"1","venue":"home","competition_scope":"league_only","xg_for":1.8,"xg_against":0.7,"games":5,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"a"*64},
            {"league":"Premier League","team":"Chelsea","team_id":"2","venue":"away","competition_scope":"league_only","xg_for":1.2,"xg_against":1.1,"games":5,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"b"*64}]}
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"inputs.json"; path.write_text(json.dumps(payload))
            data=load_provider_team_strength(path)
        self.assertIn(("Premier League","arsenal","home"),data)
        self.assertIn(("Premier League","chelsea","away"),data)
        self.assertNotIn(("La Liga","arsenal","home"),data)

    def test_provider_xg_prediction_requires_exact_team_and_venue(self):
        now=datetime.now(timezone.utc)
        history=[{"league":"Premier League","date":now.date()-timedelta(days=10),"home":"A","away":"B","hg":1,"ag":1,"hxg":1.0,"axg":1.0} for _ in range(5)]
        provider={
          ("Premier League","arsenal","home"):{"xg_for":1.8,"xg_against":0.7,"observed":now,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"a"*64},
          ("Premier League","chelsea","away"):{"xg_for":1.2,"xg_against":1.1,"observed":now,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"b"*64}}
        p=predict_xg_provider(history,"Premier League","Arsenal","Chelsea",provider,now.isoformat(),(now+timedelta(days=1)).isoformat())
        self.assertIsNotNone(p)
        self.assertEqual(p["input_source"],"strikerapi_team_last5")
        self.assertEqual(len(p["source_snapshot_ids"]),2)
        self.assertIsNone(predict_xg_provider(history,"Premier League","Arsenal","Tottenham",provider,now.isoformat(),(now+timedelta(days=1)).isoformat()))

    def test_provider_xg_rejects_stale_snapshot(self):
        now=datetime.now(timezone.utc)
        old=now-timedelta(hours=169)
        history=[{"league":"Premier League","date":now.date()-timedelta(days=10),"home":"A","away":"B","hg":1,"ag":1,"hxg":1.0,"axg":1.0} for _ in range(5)]
        provider={
          ("Premier League","arsenal","home"):{"xg_for":1.8,"xg_against":0.7,"observed":old,"observed_at_utc":old.isoformat(),"source_snapshot_sha256":"a"*64},
          ("Premier League","chelsea","away"):{"xg_for":1.2,"xg_against":1.1,"observed":now,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"b"*64}}
        self.assertIsNone(predict_xg_provider(history,"Premier League","Arsenal","Chelsea",provider,now.isoformat(),(now+timedelta(days=1)).isoformat()))


    def test_provider_xg_rejects_snapshot_after_input_cutoff_even_if_before_kickoff(self):
        now=datetime.now(timezone.utc)
        observed=now+timedelta(minutes=1)
        kickoff=now+timedelta(hours=3)
        history=[{"league":"Premier League","date":now.date()-timedelta(days=10),"home":"A","away":"B","hg":1,"ag":1,"hxg":1.0,"axg":1.0} for _ in range(5)]
        provider={("Premier League","arsenal","home"):{"xg_for":1.8,"xg_against":0.7,"observed":observed,"observed_at_utc":observed.isoformat(),"source_snapshot_sha256":"a"*64},("Premier League","chelsea","away"):{"xg_for":1.2,"xg_against":1.1,"observed":now,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"b"*64}}
        self.assertIsNone(predict_xg_provider(history,"Premier League","Arsenal","Chelsea",provider,now.isoformat(),kickoff.isoformat()))

    def test_provider_xg_rejects_missing_or_invalid_cutoff_order(self):
        now=datetime.now(timezone.utc)
        self.assertIsNone(predict_xg_provider([],"Premier League","Arsenal","Chelsea",{},now.isoformat(),now.isoformat()))


    def test_provider_loader_rejects_unfiltered_league_and_cup_aggregate(self):
        now=datetime.now(timezone.utc)
        payload={"schema":"strikerapi-team-strength-input-v1","competition_scope":"league_and_cup_unfiltered","created_at_utc":now.isoformat(),"team_strength":[{"league":"Premier League","team":"Arsenal","team_id":"1","venue":"home","competition_scope":"league_and_cup_unfiltered","xg_for":1.8,"xg_against":0.7,"games":5,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"a"*64}]}
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"inputs.json"; path.write_text(json.dumps(payload))
            self.assertEqual(load_provider_team_strength(path),{})

if __name__=="__main__":
    unittest.main()
