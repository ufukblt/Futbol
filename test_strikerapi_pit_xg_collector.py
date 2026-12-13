import csv, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from strikerapi_pit_xg_collector import collect, read_games, summarize_events
from offline_model_engine import load_provider_team_strength

class PITXGCollectorTests(unittest.TestCase):
    def test_sums_only_point_in_time_shot_xg_by_exact_team_id(self):
        payload={"data":{"events":[
            {"team_id":"H","shot":{"xg":0.9,"xg_point_in_time":0.2}},
            {"team_id":"A","shot":{"xg":0.8,"xg_point_in_time":0.1}},
            {"team_id":"H","shot":{"xg":0.3,"xg_point_in_time":0.25}},
            {"team_id":"OTHER","shot":{"xg_point_in_time":0.7}},
            {"team_id":"H","type":"foul"},
        ]}}
        xg,counts,missing,total=summarize_events(payload,"H","A")
        self.assertAlmostEqual(xg["H"],0.45)
        self.assertAlmostEqual(xg["A"],0.1)
        self.assertEqual(counts,{"H":2,"A":1})
        self.assertEqual(missing,{"H":0,"A":0})
        self.assertEqual(total,5)

    def test_missing_point_in_time_xg_is_null_not_zero(self):
        payload={"data":{"events":[{"team_id":"H","shot":{"xg":0.4,"xg_point_in_time":None}}]}}
        xg,counts,missing,total=summarize_events(payload,"H","A")
        self.assertIsNone(xg["H"])
        self.assertEqual(missing["H"],1)

    def test_rejects_non_league_stage_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"games.csv"
            p.write_text("game_id,league,stage,kickoff_utc,home_team,away_team,home_team_id,away_team_id\n"
                         "1,Premier League,knockout,2026-12-01T12:00:00Z,A,B,H,A\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"stage=league"):
                read_games(p)
            p.write_text("game_id,league,stage,kickoff_utc,home_team,away_team,home_team_id,away_team_id\n"
                         "1,Premier League,league,2026-12-01T12:00:00Z,A,B,H,A\n"
                         "1,Premier League,league,2026-12-02T12:00:00Z,A,B,H,A\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"duplicate game_id"):
                read_games(p)

    def test_builds_venue_specific_five_match_league_only_model_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/"games.csv"
            rows=[]
            for i in range(5):
                rows.append([str(i+1),"Premier League","league",f"2026-12-{i+1:02d}T12:00:00Z","Team H","Team A","H","A"])
            with source.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["game_id","league","stage","kickoff_utc","home_team","away_team","home_team_id","away_team_id"]);w.writerows(rows)
            payload={"data":{"events":[
                {"team_id":"H","shot":{"xg":0.9,"xg_point_in_time":0.2}},
                {"team_id":"A","shot":{"xg":0.8,"xg_point_in_time":0.1}},
            ]}}
            with patch("strikerapi_pit_xg_collector.post",return_value=(payload,200,{})):
                result=collect(source,root/"out","test-key",max_credits=50,delay=0)
            self.assertEqual(result["estimated_credits_used"],50)
            self.assertEqual(result["matches_collected"],5)
            self.assertEqual(result["team_strength_rows"],2)
            model=json.loads((root/"out"/"model_inputs.json").read_text())
            self.assertEqual(model["competition_scope"],"league_only")
            self.assertEqual(model["minimum_games_per_team_venue"],5)
            self.assertTrue(model["model_ready"])
            home=next(x for x in model["team_strength"] if x["venue"]=="home")
            away=next(x for x in model["team_strength"] if x["venue"]=="away")
            self.assertAlmostEqual(home["xg_for"],0.2)
            self.assertAlmostEqual(home["xg_against"],0.1)
            self.assertAlmostEqual(away["xg_for"],0.1)
            self.assertAlmostEqual(away["xg_against"],0.2)
            self.assertEqual(home["games"],5)
            self.assertTrue(home["source_snapshot_sha256"])
            provider=load_provider_team_strength(root/"out"/"model_inputs.json")
            self.assertEqual(len(provider),2)
            self.assertIn(("Premier League","team h","home"),provider)
            self.assertIn(("Premier League","team a","away"),provider)

    def test_three_match_probe_is_diagnostic_not_model_input(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/"games.csv"
            rows=[[str(i+1),"Premier League","league",f"2026-12-{i+1:02d}T12:00:00Z","Team H","Team A","H","A"] for i in range(3)]
            with source.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["game_id","league","stage","kickoff_utc","home_team","away_team","home_team_id","away_team_id"]);w.writerows(rows)
            payload={"data":{"events":[{"team_id":"H","shot":{"xg_point_in_time":0.2}},
                                      {"team_id":"A","shot":{"xg_point_in_time":0.1}}]}}
            with patch("strikerapi_pit_xg_collector.post",return_value=(payload,200,{})):
                result=collect(source,root/"out","test-key",max_credits=30,delay=0)
            self.assertEqual(result["matches_collected"],3)
            self.assertEqual(result["team_strength_rows"],0)
            model=json.loads((root/"out"/"model_inputs.json").read_text())
            self.assertEqual(model["team_strength"],[])
            self.assertFalse(model["model_ready"])
            self.assertEqual(load_provider_team_strength(root/"out"/"model_inputs.json"),{})

    def test_credit_budget_is_hard_capped(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"games.csv"
            source.write_text("game_id,league,stage,kickoff_utc,home_team,away_team,home_team_id,away_team_id\n"
                              "1,Premier League,league,2026-12-01T12:00:00Z,A,B,H,A\n"
                              "2,Premier League,league,2026-12-02T12:00:00Z,A,B,H,A\n",encoding="utf-8")
            payload={"data":{"events":[]}}
            with patch("strikerapi_pit_xg_collector.post",return_value=(payload,200,{})) as mock:
                result=collect(source,Path(d)/"out","test-key",max_credits=10,delay=0)
            self.assertEqual(result["estimated_credits_used"],10)
            self.assertEqual(result["matches_collected"],1)
            self.assertEqual(result["budget_skipped_matches"],1)
            self.assertEqual(mock.call_count,1)

    def test_credit_cap_rejects_more_than_400(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"10..400"):
                collect(Path(d)/"not-read.csv",Path(d)/"out","test-key",max_credits=401,delay=0)

if __name__=="__main__": unittest.main()
