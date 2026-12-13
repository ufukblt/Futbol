import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from strikerapi_pit_game_crosswalk import build,read_targets

class PITGameCrosswalkTests(unittest.TestCase):
    def test_selects_exact_home_and_away_league_history(self):
        games=[]
        for i in range(4):
            games.append({"game_id":f"h{i}","status":"final","starts_at":f"2026-12-0{4-i}T12:00:00Z",
                "home":{"name":"Home Club","team_id":"H"},"away":{"name":f"Opponent {i}","team_id":f"O{i}"}})
            games.append({"game_id":f"a{i}","status":"final","starts_at":f"2026-11-2{4-i}T12:00:00Z",
                "home":{"name":f"Opponent A{i}","team_id":f"OA{i}"},"away":{"name":"Away Club","team_id":"A"}})
        # Same-day and post-target matches must never enter historical form/xG inputs.
        games.extend([
            {"game_id":"same-day","status":"final","starts_at":"2026-12-12T08:00:00Z","home":{"name":"Home Club","team_id":"H"},"away":{"name":"Same Day Opponent","team_id":"SD"}},
            {"game_id":"future","status":"final","starts_at":"2026-12-13T08:00:00Z","home":{"name":"Home Club","team_id":"H"},"away":{"name":"Future Opponent","team_id":"FU"}},
        ])
        payload={"data":{"games":games}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text("date,league,home_team,away_team\n2026-12-12,Premier League,Home Club,Away Club\n",encoding="utf-8")
            with patch("strikerapi_pit_game_crosswalk.post",return_value=(payload,200,{})) as mock:
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=10)
            self.assertEqual(result["unique_pit_games"],8)
            selected=(Path(d)/"out"/"pit_games.csv").read_text()
            self.assertNotIn("same-day",selected)
            self.assertNotIn("future",selected)
            self.assertEqual(result["estimated_credits_used"],4)
            self.assertEqual(mock.call_count,2)
            self.assertEqual({call.args[1]["team"] for call in mock.call_args_list}, {"Home Club", "Away Club"})
            rows=(Path(d)/"out"/"pit_games.csv").read_text().splitlines()
            self.assertEqual(len(rows),9)
            self.assertTrue(all(",league," in ("," + line + ",") for line in rows[1:]))

    def test_team_queries_are_scoped_and_budgeted_per_unique_club(self):
        payload={"data":{"games":[]}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text(
                "date,league,home_team,away_team\n"
                "2026-12-12,Premier League,Arsenal,Chelsea\n"
                "2026-12-13,Premier League,Arsenal,Liverpool\n",
                encoding="utf-8"
            )
            with patch("strikerapi_pit_game_crosswalk.post",return_value=(payload,200,{})) as mock:
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=6)
            self.assertEqual(result["unique_target_teams"],3)
            self.assertEqual(result["team_schedule_queries"],3)
            self.assertEqual(result["estimated_credits_used"],6)
            self.assertEqual(mock.call_count,3)
            for call in mock.call_args_list:
                params=call.args[1]
                self.assertEqual(params["stage"],"league")
                self.assertEqual(params["status"],"final")
                self.assertEqual(params["limit"],100)

    def test_provider_credit_balance_stops_additional_team_queries(self):
        games=[{"game_id":"g1","status":"final","starts_at":"2026-12-01T12:00:00Z",
            "home":{"name":"Home Club","team_id":"H"},"away":{"name":"Away Club","team_id":"A"}}]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text("date,league,home_team,away_team\n2026-12-12,Premier League,Home Club,Away Club\n",encoding="utf-8")
            with patch("strikerapi_pit_game_crosswalk.post",return_value=({"data":{"games":games}},200,{"X-Credits-Remaining":"1"})) as mock:
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=10)
            self.assertEqual(mock.call_count,1)
            self.assertEqual(result["estimated_credits_used"],2)
            self.assertEqual(result["provider_credits_remaining"],1)
            self.assertTrue(any(x["error"]=="PROVIDER_CREDITS_LOW" for x in result["errors"]))

    def test_successful_but_malformed_response_still_consumes_credit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text(
                "date,league,home_team,away_team\n"
                "2026-12-12,Premier League,Arsenal,Chelsea\n",
                encoding="utf-8"
            )
            with patch("strikerapi_pit_game_crosswalk.post",return_value=({"data":{}},200,{})) as mock:
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=2)
            self.assertEqual(result["estimated_credits_used"],2)
            self.assertEqual(mock.call_count,1)
            self.assertTrue(any(x["error"]=="CREDIT_BUDGET_EXHAUSTED" for x in result["errors"]))

    def test_never_fuzzy_matches_team_names(self):
        games=[{"game_id":"1","status":"final","starts_at":"2026-12-01T12:00:00Z",
            "home":{"name":"Manchester United","team_id":"1"},"away":{"name":"Chelsea","team_id":"2"}}]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text("date,league,home_team,away_team\n2026-12-12,Premier League,Man Utd,Chelsea\n",encoding="utf-8")
            with patch("strikerapi_pit_game_crosswalk.post",return_value=({"data":{"games":games}},200,{})):
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=10)
            self.assertEqual(result["unique_pit_games"],1)  # selected only for exact Chelsea away history
            self.assertTrue(any(x["error"]=="INSUFFICIENT_EXACT_VENUE_HISTORY" and x["venue"]=="home" and x["available_games"]==0 for x in result["errors"]))

if __name__=="__main__":unittest.main()
