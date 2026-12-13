import unittest, tempfile, json
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
from offline_model_engine import poisson, score_distribution, summarize, outcome, means, predict, load_provider_team_strength, predict_xg_provider, team_history_freshness, load_pitchapi_history, filter_provider_history_asof, history_provenance

class OfflineModelTests(unittest.TestCase):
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


    def test_pitchapi_history_isolated_and_requires_complete_score_and_xg(self):
        payload={"schema":"pitchapi-match-team-xg-v1","matches":[
          {"league":"Premier League","date":"2026-12-01","home_team":"Arsenal","away_team":"Chelsea",
           "home_goals":2,"away_goals":1,"score_complete":True,"home_xg":1.7,"away_xg":0.8,"xg_complete":True,
           "match_id":"m1","observed_at_utc":"2026-12-02T00:00:00Z","shot_payload_sha256":"a"*64,"match_payload_sha256":"c"*64},
          {"league":"Premier League","date":"2026-12-02","home_team":"Chelsea","away_team":"Arsenal",
           "home_goals":None,"away_goals":None,"score_complete":False,"home_xg":1.0,"away_xg":1.1,"xg_complete":True,
           "match_id":"m2","observed_at_utc":"2026-12-03T00:00:00Z","shot_payload_sha256":"b"*64}
        ]}
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"history.json"; path.write_text(json.dumps(payload))
            rows,audit=load_pitchapi_history(path)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["form_source"],"pitchapi_match_summary")
        self.assertEqual(rows[0]["xg_source"],"pitchapi_shot_expected_goals")
        self.assertEqual(rows[0]["match_snapshot_sha256"],"c"*64)
        self.assertEqual(audit["skipped_missing_score"],1)
        self.assertEqual(audit["skipped_missing_xg"],0)


    def test_pitchapi_history_is_filtered_by_observation_cutoff_and_same_day(self):
        base={"league":"Premier League","home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea",
              "hg":1,"ag":0,"hxg":1.2,"axg":0.4,"source_snapshot_sha256":"a"*64,"match_snapshot_sha256":"b"*64}
        rows=[
          {**base,"date":date(2026,12,1),"provider_match_id":"m1","observed_at_utc":"2026-12-02T00:00:00Z"},
          {**base,"date":date(2026,12,2),"provider_match_id":"m2","observed_at_utc":"2026-12-04T19:30:00Z"},
          {**base,"date":date(2026,12,4),"provider_match_id":"m3","observed_at_utc":"2026-12-04T18:00:00Z"},
          {**base,"date":date(2026,12,1),"league":"La Liga","provider_match_id":"m4","observed_at_utc":"2026-12-02T00:00:00Z"}
        ]
        eligible,audit=filter_provider_history_asof(rows,"Premier League",
            "2026-12-04T20:00:00Z","2026-12-04T19:00:00Z")
        self.assertEqual([x["provider_match_id"] for x in eligible],["m1"])
        self.assertEqual(audit["rows_eligible"],1)
        self.assertEqual(audit["rows_excluded_missing_or_late_observation"],1)
        self.assertEqual(audit["rows_excluded_same_or_future_day"],1)
        provenance=history_provenance(eligible,"Premier League","arsenal","chelsea")
        self.assertEqual(provenance["provider_match_ids"],["m1"])
        self.assertEqual(len(provenance["source_snapshot_sha256s"]),2)

    def test_pitchapi_history_asof_rejects_cutoff_at_or_after_kickoff(self):
        rows=[{"league":"Premier League","date":date(2026,12,1),"observed_at_utc":"2026-12-02T00:00:00Z"}]
        eligible,audit=filter_provider_history_asof(rows,"Premier League",
            "2026-12-04T20:00:00Z","2026-12-04T20:00:00Z")
        self.assertEqual(eligible,[])
        self.assertEqual(audit["status"],"CUTOFF_NOT_BEFORE_KICKOFF")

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

    def test_pitchapi_provider_schema_is_accepted_and_keeps_source_label(self):
        now=datetime.now(timezone.utc)
        payload={"schema":"pitchapi-team-strength-input-v1","competition_scope":"league_only",
          "team_strength":[
            {"league":"Premier League","team":"Arsenal","team_id":"t_ars","venue":"home","competition_scope":"league_only","xg_for":1.7,"xg_against":0.8,"games":5,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"a"*64,"source":"pitchapi_team_last5"},
            {"league":"Premier League","team":"Chelsea","team_id":"t_che","venue":"away","competition_scope":"league_only","xg_for":1.1,"xg_against":1.2,"games":5,"observed_at_utc":now.isoformat(),"source_snapshot_sha256":"b"*64,"source":"pitchapi_team_last5"}]}
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"inputs.json"; path.write_text(json.dumps(payload))
            data=load_provider_team_strength(path)
        self.assertEqual(data[("Premier League","arsenal","home")]["source"],"pitchapi_team_last5")
        hist=[{"league":"Premier League","date":now.date()-timedelta(days=10),"home":"A","away":"B","hg":1,"ag":1,"hxg":1.0,"axg":1.0} for _ in range(5)]
        p=predict_xg_provider(hist,"Premier League","Arsenal","Chelsea",data,now.isoformat(),(now+timedelta(days=1)).isoformat())
        self.assertEqual(p["input_source"],"pitchapi_team_last5")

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
