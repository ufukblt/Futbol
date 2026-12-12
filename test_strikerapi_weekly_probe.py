import tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
import strikerapi_weekly_probe as wp

def schedule(label, slug):
    return {"data":{"games":[{"game_id":slug+"-1","starts_at":"2099-01-01T12:00:00Z","status":"scheduled",
        "home":{"team_id":slug+"-h","name":label+" Home"},
        "away":{"team_id":slug+"-a","name":label+" Away"}}]}}

class WeeklyProbeTests(unittest.TestCase):
    def test_five_league_probe_respects_budget_and_selects_all_leagues(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                slug=params["league"]
                labels={v:k for k,v in wp.LEAGUES.items()}
                return schedule(labels[slug],slug),200,{}
            if endpoint=="get_team_stats":
                return {"data":{"teams":[{"team_id":params["team"],"xg_for":1.2,"xg_against":0.8,"games":5}]}},200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertEqual(len(result["selected_matches"]),5)
            self.assertEqual(len(result["team_xg_coverage"]),10)
            self.assertLessEqual(result["estimated_credits_used"],110)
            self.assertFalse(result["raw_payloads_committed"])
            self.assertTrue(all(x["xg_for_present"] and x["xg_against_present"] for x in result["team_xg_coverage"]))
            self.assertEqual({x["venue"] for x in result["team_xg_coverage"]},{"home","away"})
            team_calls=[c for c in result["calls"] if c["endpoint"]=="get_team_stats"]
            self.assertEqual(len(team_calls),10)

    def test_budget_below_minimum_rejected_before_partial_league_sampling(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,"11..125"):
                wp.run(td,"fake",7,10)

    def test_budget_after_five_schedules_stops_before_team_xg_without_overrun(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return schedule("L",params["league"]),200,{}
            return {"data":{}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,11)
            self.assertLessEqual(result["estimated_credits_used"],11)
            self.assertEqual(len([x for x in result["calls"] if x["endpoint"]=="get_schedule"]),5)
            self.assertFalse(any(x["endpoint"]=="get_team_stats" for x in result["calls"]))


    def test_malformed_team_stats_shape_is_reported_not_as_missing_xg(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return schedule("L",params["league"]),200,{}
            if endpoint=="get_team_stats":
                return {"data":{"unexpected":[]} },200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertEqual(len(result["data_shape_errors"]),10)
            self.assertTrue(all(x["data_shape_error"] for x in result["team_xg_coverage"]))
            self.assertTrue(all(not x["xg_for_present"] for x in result["team_xg_coverage"]))

    def test_malformed_schedule_shape_is_reported(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return {"data":{"unexpected":[]}},200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertEqual(len(result["data_shape_errors"]),5)
            self.assertEqual(result["selected_matches"],[])

    def test_budget_skips_are_explicit_in_summary(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                row=schedule("L",params["league"])
                from datetime import datetime, timezone, timedelta
                row["data"]["games"][0]["starts_at"]=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
                return row,200,{}
            return {"data":{"teams":[{"xg_for":1.1,"xg_against":0.9,"games":5}]}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertTrue(result["budget_skips"])
            self.assertTrue(all(x["credits_required"]>x["remaining"] for x in result["budget_skips"]))
            self.assertLessEqual(result["estimated_credits_used"],110)


    def test_wrong_team_id_is_not_accepted_as_requested_team(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return schedule("L",params["league"]),200,{}
            if endpoint=="get_team_stats":
                return {"data":{"teams":[{"team_id":"wrong-team","xg_for":1.5,"xg_against":0.4,"games":5}]}},200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertEqual(len(result["data_shape_errors"]),10)
            self.assertTrue(all(x["data_shape_error"] for x in result["team_xg_coverage"]))
            self.assertTrue(all(not x["xg_for_present"] for x in result["team_xg_coverage"]))

    def test_null_xg_remains_missing_when_team_identity_matches(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return schedule("L",params["league"]),200,{}
            if endpoint=="get_team_stats":
                return {"data":{"teams":[{"team_id":params["team"],"xg_for":None,"xg_against":0.7,"games":5}]}},200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            self.assertFalse(result["data_shape_errors"])
            self.assertTrue(all(not x["xg_for_present"] and x["xg_against_present"] for x in result["team_xg_coverage"]))


    def test_sanitized_model_input_exports_only_validated_team_strength(self):
        def fake_post(endpoint,params,key):
            if endpoint=="get_schedule":
                return schedule({v:k for k,v in wp.LEAGUES.items()}[params["league"]],params["league"]),200,{}
            if endpoint=="get_team_stats":
                return {"data":{"teams":[{"team_id":params["team"],"xg_for":1.25,"xg_against":0.95,"games":5}]}},200,{}
            return {"data":{"ok":True}},200,{}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(wp,"post",side_effect=fake_post):
                result=wp.run(td,"fake",7,110)
            model=json.loads((Path(td)/"model_inputs.json").read_text())
            self.assertEqual(model["schema"],"strikerapi-team-strength-input-v1")
            self.assertEqual(model["competition_scope"],"league_and_cup_unfiltered")
            self.assertEqual(len(model["team_strength"]),10)
            self.assertTrue(all(x["source_snapshot_sha256"] for x in model["team_strength"]))
            self.assertTrue(all(x["xg_for"]==1.25 and x["xg_against"]==0.95 for x in model["team_strength"]))
            self.assertTrue(all(x["team_id"] for x in model["team_strength"]))

if __name__=="__main__": unittest.main()
