import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_historical_team_membership_candidates import build_candidates, write_candidates

class HistoricalTeamMembershipCandidateTests(unittest.TestCase):
    def test_candidates_are_deduplicated_unverified_and_provenance_backed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path, manifest_path = root / "matches.csv", root / "manifest.json"
            teams_path, aliases_path = root / "teams.csv", root / "aliases.csv"
            with csv_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["date", "league", "home", "away", "home_goals", "away_goals", "source", "season"])
                w.writerow(["2025-08-01", "Premier League", "Arsenal", "Liverpool", 1, 0, "OpenFootball", "2025-26"])
                w.writerow(["2025-08-08", "Premier League", "Liverpool", "Arsenal", 0, 2, "OpenFootball", "2025-26"])
                w.writerow(["2025-08-09", "La Liga", "Real Madrid", "FC Barcelona", 2, 1, "OpenFootball", "2025-26"])
            source = {"repository": "openfootball/england", "commit": "a" * 40,
                      "path": "2025-26/1-premierleague.txt", "url": "https://example.test/source",
                      "sha256": "b" * 64, "coverage_status": "COMPLETE"}
            manifest = {"license": "CC0-1.0", "season_start": "2014-15", "season_end": "2025-26",
                        "sources": {"Premier League": {"2025-26": source},
                                    "La Liga": {"2025-26": {**source, "repository": "openfootball/espana"}}}}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            teams_path.write_text("team_id,country_code,canonical_key,canonical_name,status,evidence_url,verified_at_utc\nT1,GB,arsenal,Arsenal,VERIFIED,x,now\n", encoding="utf-8")
            aliases_path.write_text("provider,league_code,provider_team_id,alias,team_id,status,evidence_url,verified_at_utc\nofficial,PL,,Arsenal,T1,VERIFIED,x,now\n", encoding="utf-8")

            candidates, summary = build_candidates(csv_path, manifest_path, teams_path, aliases_path)
            self.assertEqual(len(candidates), 4)
            arsenal = next(r for r in candidates if r["source_team_name"] == "Arsenal")
            self.assertEqual(arsenal["candidate_status"], "UNVERIFIED")
            self.assertEqual(arsenal["canonical_team_id"], "")
            self.assertEqual(arsenal["suggested_team_id"], "T1")
            self.assertEqual(summary["verified_canonical_assignments"], 0)
            self.assertEqual(summary["candidate_rows"], 4)
            out_csv, out_json = root / "out.csv", root / "out.json"
            write_candidates(candidates, summary, out_csv, out_json)
            self.assertTrue(out_csv.exists())
            self.assertEqual(json.loads(out_json.read_text())["status"], "CANDIDATES_ONLY_UNVERIFIED")

    def test_unverified_historical_alias_is_candidate_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path, manifest_path = root / "matches.csv", root / "manifest.json"
            teams_path, aliases_path = root / "teams.csv", root / "aliases.csv"
            with csv_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["date", "league", "home", "away", "home_goals", "away_goals", "source", "season"])
                w.writerow(["2018-08-01", "Bundesliga", "Hannover 96", "Bayern München", 1, 0, "OpenFootball", "2018-19"])
            source = {"repository":"openfootball/deutschland","commit":"a"*40,
                      "path":"2018-19/1-bundesliga.txt","url":"https://example.test/source",
                      "sha256":"b"*64,"coverage_status":"COMPLETE"}
            manifest_path.write_text(json.dumps({"license":"CC0-1.0","sources":{"Bundesliga":{"2018-19":source}}}),encoding="utf-8")
            teams_path.write_text("team_id,country_code,canonical_key,canonical_name,status,evidence_url,verified_at_utc\nT1,DE,hannover-96,Hannover 96,UNVERIFIED,x,\nT2,DE,fc-bayern-munchen,FC Bayern München,VERIFIED,x,now\n",encoding="utf-8")
            aliases_path.write_text("provider,league_code,provider_team_id,alias,team_id,status,evidence_url,verified_at_utc\nopenfootball-historical,BL,,Hannover 96,T1,UNVERIFIED,x,\nofficial,BL,,Bayern München,T2,UNVERIFIED,x,\n",encoding="utf-8")
            candidates, summary = build_candidates(csv_path, manifest_path, teams_path, aliases_path)
            hannover = next(r for r in candidates if r["source_team_name"] == "Hannover 96")
            self.assertEqual(hannover["candidate_status"], "UNVERIFIED")
            self.assertEqual(hannover["canonical_team_id"], "")
            self.assertEqual(hannover["suggested_team_id"], "T1")
            self.assertEqual(hannover["suggestion_reason"], "EXACT_ALIAS_CANDIDATE_UNVERIFIED")
            self.assertEqual(summary["verified_canonical_assignments"], 0)

    def test_non_cc0_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "matches.csv").write_text("date,league,home,away,season\n", encoding="utf-8")
            (root / "manifest.json").write_text(json.dumps({"license": "CC BY-NC 4.0"}), encoding="utf-8")
            (root / "teams.csv").write_text("team_id,country_code,canonical_key,canonical_name,status,evidence_url,verified_at_utc\n", encoding="utf-8")
            (root / "aliases.csv").write_text("provider,league_code,provider_team_id,alias,team_id,status,evidence_url,verified_at_utc\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "CC0-1.0"):
                build_candidates(root / "matches.csv", root / "manifest.json", root / "teams.csv", root / "aliases.csv")

if __name__ == "__main__":
    unittest.main()
