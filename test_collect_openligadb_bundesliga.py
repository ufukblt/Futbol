import tempfile
import unittest
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook

from collect_openligadb_bundesliga import (
    openligadb_final_rows, espn_day_rows, reconcile_sources,
    date_cluster_partition, compare_with_workbook, create_qa_workbook, normalized_team,
)


def openliga_match(match_id=1, day="2026-08-28", home="FC Bayern München",
                   away="VfB Stuttgart", hg=5, ag=1, finished=True):
    return {
        "matchID": match_id,
        "matchDateTimeUTC": day + "T18:30:00Z",
        "matchIsFinished": finished,
        "team1": {"teamName": home},
        "team2": {"teamName": away},
        "matchResults": [{"resultTypeID": 1, "pointsTeam1": 2, "pointsTeam2": 0},
                         {"resultTypeID": 2, "pointsTeam1": hg, "pointsTeam2": ag}],
    }


def espn_event(day="2026-08-28", home="FC Bayern Munich", away="VfB Stuttgart",
               hg="5", ag="1"):
    return {
        "status": {"type": {"completed": True}},
        "competitions": [{"competitors": [
            {"homeAway": "home", "team": {"displayName": home}, "score": hg},
            {"homeAway": "away", "team": {"displayName": away}, "score": ag},
        ]}],
    }


def make_workbook(path, rows=()):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mac_Duzeyi"
    ws.append(["Lig", "Tarih", "Ev Sahibi", "Deplasman", "Ev Gol", "Dep Gol", "Ev xG", "Dep xG"])
    for r in rows:
        ws.append(["Bundesliga", date.fromisoformat(r["date"]), r["home"], r["away"],
                   r["home_goals"], r["away_goals"], r.get("home_xg"), r.get("away_xg")])
    wb.save(path)
    wb.close()


class BundesligaSupplementTests(unittest.TestCase):
    def test_explicit_espn_aliases_cover_promoted_bundesliga_clubs(self):
        self.assertEqual(normalized_team("FC Cologne"), normalized_team("1. FC Köln"))
        self.assertEqual(normalized_team("TSG Hoffenheim"), normalized_team("TSG 1899 Hoffenheim"))
        self.assertEqual(normalized_team("SV Elversberg"), normalized_team("SV 07 Elversberg"))
        self.assertEqual(normalized_team("Hamburg SV"), normalized_team("Hamburger SV"))
        self.assertEqual(normalized_team("FC Bayern Munich"), normalized_team("FC Bayern München"))

    def test_openligadb_only_accepts_finished_matches_with_unique_final_score(self):
        rows = openligadb_final_rows([
            openliga_match(),
            openliga_match(match_id=2, finished=False),
            {**openliga_match(match_id=3), "matchResults": []},
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["home_goals"], rows[0]["away_goals"]), (5, 1))
        self.assertEqual(rows[0]["license"], "ODbL-1.0")

    def test_parser_accepts_legacy_pascal_case_schema(self):
        row = openliga_match()
        pascal = {
            "MatchID": row["matchID"], "MatchDateTimeUTC": row["matchDateTimeUTC"],
            "MatchIsFinished": row["matchIsFinished"],
            "Team1": {"TeamName": row["team1"]["teamName"]},
            "Team2": {"TeamName": row["team2"]["teamName"]},
            "MatchResults": [{"ResultTypeID": 2, "PointsTeam1": 5, "PointsTeam2": 1}],
        }
        self.assertEqual(len(openligadb_final_rows([pascal])), 1)

    def test_openligadb_duplicate_ids_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "duplicated"):
            openligadb_final_rows([openliga_match(), openliga_match()])

    def test_espn_crosscheck_requires_exact_fixture_and_identical_score(self):
        ol = openligadb_final_rows([openliga_match()])
        day_rows = espn_day_rows({"events": [espn_event()]}, "2026-08-28")
        result = reconcile_sources(ol, {"2026-08-28": day_rows})
        self.assertEqual(len(result["verified"]), 1)
        self.assertEqual(len(result["conflicts"]), 0)
        conflict = espn_day_rows({"events": [espn_event(hg="4")]}, "2026-08-28")
        result = reconcile_sources(ol, {"2026-08-28": conflict})
        self.assertEqual(len(result["verified"]), 0)
        self.assertEqual(len(result["conflicts"]), 1)

    def test_same_day_clusters_are_never_split(self):
        rows = [{"date": "2026-08-28"} for _ in range(9)]
        rows += [{"date": "2026-09-05"} for _ in range(9)]
        rows += [{"date": "2026-09-12"} for _ in range(9)]
        result = date_cluster_partition(rows, minimum=9)
        self.assertTrue(result["three_windows_feasible_without_splitting_dates"])
        self.assertEqual(result["best_partition_counts"], [9, 9, 9])

    def test_verified_missing_match_is_qa_only_and_xg_stays_null(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "canonical.xlsx"
            qa = Path(tmp) / "qa.xlsx"
            make_workbook(source)
            verified = openligadb_final_rows([openliga_match()])
            reconciled = compare_with_workbook(source, verified, today=date(2026, 12, 17))
            self.assertEqual(reconciled["verified_missing_from_workbook"], 1)
            before = create_qa_workbook(source, qa, reconciled["supplement_rows"])
            self.assertFalse(before["canonical_workbook_modified"])
            self.assertEqual(before["canonical_sha256_before"], before["canonical_sha256_after"])
            original = load_workbook(source, data_only=True)
            copy = load_workbook(qa, data_only=True)
            self.assertEqual(original["Mac_Duzeyi"].max_row, 1)
            self.assertEqual(copy["Mac_Duzeyi"].max_row, 2)
            appended = list(copy["Mac_Duzeyi"].iter_rows(values_only=True))[1]
            self.assertEqual(appended[0], "Bundesliga")
            self.assertIsNone(appended[6])
            self.assertIsNone(appended[7])
            original.close()
            copy.close()


    def test_workbook_aliases_prevent_duplicate_source_supplement(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx"
            make_workbook(source,[{
                "date":"2026-08-29","home":"Mainz 05","away":"Paderborn",
                "home_goals":1,"away_goals":0,
            }])
            wb=load_workbook(source)
            aliases=wb.create_sheet("Takim_Adi_Denetimi")
            aliases.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı"])
            aliases.append(["Bundesliga","1. FSV Mainz 05","Mainz 05"])
            aliases.append(["Bundesliga","SC Paderborn 07","Paderborn"])
            wb.save(source)
            wb.close()
            verified=openligadb_final_rows([openliga_match(
                day="2026-08-29",home="1. FSV Mainz 05",away="SC Paderborn 07",hg=1,ag=0
            )])
            result=compare_with_workbook(source,verified,today=date(2026,12,17))
            self.assertEqual(result["verified_missing_from_workbook"],0)
            self.assertEqual(len(result["verified_score_conflicts_with_workbook"]),0)

    def test_existing_score_conflict_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "canonical.xlsx"
            make_workbook(source, [{
                "date": "2026-08-28", "home": "FC Bayern München",
                "away": "VfB Stuttgart", "home_goals": 4, "away_goals": 1,
            }])
            verified = openligadb_final_rows([openliga_match()])
            result = compare_with_workbook(source, verified, today=date(2026, 12, 17))
            self.assertEqual(result["verified_missing_from_workbook"], 0)
            self.assertEqual(len(result["verified_score_conflicts_with_workbook"]), 1)


if __name__ == "__main__":
    unittest.main()
