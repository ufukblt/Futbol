import csv,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from strikerapi_pit_game_crosswalk import build,read_targets

class PITGameCrosswalkTests(unittest.TestCase):
    # Keep csv imported explicitly: provider_results.csv is part of the public sanitized audit output.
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
            self.assertEqual(result["estimated_credits_used"],2)
            self.assertEqual(mock.call_count,1)
            rows=(Path(d)/"out"/"pit_games.csv").read_text().splitlines()
            self.assertEqual(len(rows),9)
            self.assertTrue(all(",league," in ("," + line + ",") for line in rows[1:]))

    def test_exports_sanitized_final_scores_with_provenance(self):
        payload={"data":{"games":[{"game_id":"provider-1","status":"final","starts_at":"2026-12-10T12:00:00Z",
            "home":{"name":"Home Club","team_id":"H","score":2},
            "away":{"name":"Away Club","team_id":"A","score":1}}]}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text("date,league,home_team,away_team\n2026-12-12,Premier League,Home Club,Away Club\n",encoding="utf-8")
            with patch("strikerapi_pit_game_crosswalk.post",return_value=(payload,200,{})):
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=10)
            self.assertEqual(result["provider_results_rows"],1)
            with (Path(d)/"out"/"provider_results.csv").open(encoding="utf-8",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(rows[0]["home_goals"],"2")
            self.assertEqual(rows[0]["away_goals"],"1")
            self.assertEqual(len(rows[0]["source_response_sha256"]),64)
            self.assertTrue(rows[0]["retrieved_at_utc"])

    def test_never_fuzzy_matches_team_names(self):
        games=[{"game_id":"1","status":"final","starts_at":"2026-12-01T12:00:00Z",
            "home":{"name":"Manchester United","team_id":"1"},"away":{"name":"Chelsea","team_id":"2"}}]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"targets.csv"
            p.write_text("date,league,home_team,away_team\n2026-12-12,Premier League,Man Utd,Chelsea\n",encoding="utf-8")
            with patch("strikerapi_pit_game_crosswalk.post",return_value=({"data":{"games":games}},200,{})):
                result=build(read_targets(p),Path(d)/"out","test-key",last=4,max_credits=10)
            self.assertEqual(result["unique_pit_games"],1)  # selected only for exact Chelsea away history
            self.assertTrue(any(x["error"]=="INSUFFICIENT_EXACT_VENUE_HISTORY" and x["home_games"]==0 for x in result["errors"]))

if __name__=="__main__":unittest.main()
