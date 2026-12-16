import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook

from prepare_phase1_qa_workbook import prepare


class PreparePhase1QaWorkbookTests(unittest.TestCase):
    def make_workbook(self, path):
        wb=Workbook()
        ws=wb.active
        ws.title="Mac_Duzeyi"
        ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
        ws.append(["Bundesliga",date(2026,8,15),"Bayern München","VfB Stuttgart",2,1,None,None])
        wb.save(path)
        wb.close()

    def make_history(self, path, rows):
        fields=["date","league","home","away","home_goals","away_goals","source","season"]
        with path.open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_appends_only_prior_results_for_current_season_teams_and_keeps_xg_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx"
            output=Path(tmp)/"qa.xlsx"
            history=Path(tmp)/"history.csv"
            self.make_workbook(source)
            self.make_history(history,[
                {"date":"2025-09-10","league":"Bundesliga","home":"Bayern München","away":"Borussia Dortmund","home_goals":3,"away_goals":1,"source":"OpenFootball","season":"2025-26"},
                {"date":"2025-09-11","league":"Bundesliga","home":"Bayer Leverkusen","away":"Bayern München","home_goals":0,"away_goals":2,"source":"OpenFootball","season":"2025-26"},
                {"date":"2025-09-12","league":"Bundesliga","home":"Mainz","away":"Augsburg","home_goals":1,"away_goals":1,"source":"OpenFootball","season":"2025-26"},
            ])
            manifest=prepare(source,history,output,date(2026,7,1))
            self.assertEqual(manifest["historical_rows_appended"],2)
            self.assertEqual(manifest["historical_rows_skipped_no_current_team"],1)
            self.assertFalse(manifest["canonical_workbook_modified"])
            original=load_workbook(source,data_only=True)
            qa=load_workbook(output,data_only=True)
            self.assertEqual(original["Mac_Duzeyi"].max_row,2)
            self.assertEqual(qa["Mac_Duzeyi"].max_row,4)
            appended=list(qa["Mac_Duzeyi"].iter_rows(values_only=True))[2:]
            self.assertTrue(all(row[6] is None and row[7] is None for row in appended))
            original.close()
            qa.close()

    def test_rejects_wrong_source_or_season(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx"
            output=Path(tmp)/"qa.xlsx"
            history=Path(tmp)/"history.csv"
            self.make_workbook(source)
            self.make_history(history,[{
                "date":"2025-09-10","league":"Bundesliga","home":"Bayern München",
                "away":"Borussia Dortmund","home_goals":3,"away_goals":1,
                "source":"ESPN","season":"2025-26"
            }])
            with self.assertRaisesRegex(ValueError,"source/season mismatch"):
                prepare(source,history,output,date(2026,7,1))


if __name__=="__main__":
    unittest.main()
