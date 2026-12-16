import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook, load_workbook

from prepare_xgmind_prior_qa_workbook import prepare, LEAGUES


EXPECTED={"Premier League":379,"La Liga":379,"Bundesliga":306,"Serie A":380,"Ligue 1":306}
COUNTRIES={"Premier League":"England","La Liga":"Spain","Bundesliga":"Germany","Serie A":"Italy","Ligue 1":"France"}
TEAM_COUNTS={"Premier League":20,"La Liga":20,"Bundesliga":18,"Serie A":20,"Ligue 1":18}


class PrepareXgmindPriorQaTests(unittest.TestCase):
    def make_workbook(self,path):
        wb=Workbook()
        ws=wb.active;ws.title="Mac_Duzeyi"
        ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
        aliases=wb.create_sheet("Takim_Adi_Denetimi")
        aliases.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı"])
        for league,n in TEAM_COUNTS.items():
            teams=[f"{league} Team {i:02d}" for i in range(n)]
            if league=="Bundesliga":
                teams[0]="Mainz 05"
                aliases.append(["Bundesliga","1. FSV Mainz 05","Mainz 05"])
            for i in range(0,n,2):
                ws.append([league,date(2026,8,15),teams[i],teams[i+1],1,0,1.2,0.8])
        wb.save(path);wb.close()

    def make_dataset(self,path):
        fields=["match_id","match_date","league","country","home_team","away_team",
                "home_score","away_score","xg_home","xg_away","data_provider"]
        with path.open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
            for league,n in TEAM_COUNTS.items():
                teams=[f"{league} Team {i:02d}" for i in range(n)]
                if league=="Bundesliga":
                    teams[0]="1. FSV Mainz 05"
                k=0
                for home in range(n):
                    for away in range(n):
                        if home==away: continue
                        if k>=EXPECTED[league]: break
                        day=date(2025,8,1)+timedelta(days=k%280)
                        writer.writerow({
                            "match_id":f"{league[:2]}-{k:04d}",
                            "match_date":day.isoformat(),"league":league,"country":COUNTRIES[league],
                            "home_team":teams[home],"away_team":teams[away],
                            "home_score":1,"away_score":0,"xg_home":1.35,"xg_away":0.72,
                            "data_provider":"https://xgmind.com"
                        })
                        k+=1
                    if k>=EXPECTED[league]: break
                self.assertEqual(k,EXPECTED[league])

    def test_builds_separate_prior_xg_copy_and_clears_current_provider_xg(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx";history=Path(tmp)/"xgmind.csv";output=Path(tmp)/"xgmind_qa.xlsx"
            self.make_workbook(source);self.make_dataset(history)
            manifest=prepare(source,history,output)
            self.assertEqual(manifest["historical_rows_appended"],sum(EXPECTED.values()))
            self.assertEqual(manifest["appended_by_league"],EXPECTED)
            self.assertFalse(manifest["canonical_workbook_modified"])
            self.assertEqual(manifest["current_season_rows_with_any_xg_cleared"],sum(n//2 for n in TEAM_COUNTS.values()))
            self.assertEqual(manifest["current_season_xg_values_cleared"],2*sum(n//2 for n in TEAM_COUNTS.values()))
            self.assertTrue(all(not v for v in manifest["current_teams_without_three_prior_xg_matches"].values()))
            original=load_workbook(source,data_only=True);qa=load_workbook(output,data_only=True)
            self.assertEqual(original["Mac_Duzeyi"].max_row,1+sum(n//2 for n in TEAM_COUNTS.values()))
            self.assertEqual(qa["Mac_Duzeyi"].max_row,original["Mac_Duzeyi"].max_row+sum(EXPECTED.values()))
            for row in list(qa["Mac_Duzeyi"].iter_rows(values_only=True))[1:1+sum(n//2 for n in TEAM_COUNTS.values())]:
                self.assertIsNone(row[6]);self.assertIsNone(row[7])
            appended=list(qa["Mac_Duzeyi"].iter_rows(values_only=True))[1+sum(n//2 for n in TEAM_COUNTS.values()):]
            self.assertTrue(all(row[6]==1.35 and row[7]==0.72 for row in appended))
            original.close();qa.close()

    def test_xgmind_source_alias_is_added_to_qa_copy_and_resolves_prior_team(self):
        from offline_model_engine import load_matches
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx";history=Path(tmp)/"xgmind.csv";output=Path(tmp)/"xgmind_qa.xlsx"
            self.make_workbook(source);self.make_dataset(history)
            wb=load_workbook(source)
            ws=wb["Mac_Duzeyi"]
            for row in range(2,ws.max_row+1):
                if ws.cell(row,1).value=="Premier League":
                    if ws.cell(row,3).value=="Premier League Team 00":
                        ws.cell(row,3).value="Spurs"
                    if ws.cell(row,4).value=="Premier League Team 00":
                        ws.cell(row,4).value="Spurs"
            wb.save(source);wb.close()
            rows=list(csv.DictReader(history.open(encoding="utf-8-sig")))
            for row in rows:
                if row["home_team"]=="Premier League Team 00":
                    row["home_team"]="Tottenham"
                if row["away_team"]=="Premier League Team 00":
                    row["away_team"]="Tottenham"
            with history.open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
            manifest=prepare(source,history,output)
            self.assertTrue(any(x["source_name"]=="Tottenham" and x["canonical_key"]=="spurs"
                                for x in manifest["xgmind_source_aliases_added_to_qa_copy"]))
            qa_wb=load_workbook(output,data_only=True)
            alias_rows=list(qa_wb["Takim_Adi_Denetimi"].iter_rows(values_only=True))
            self.assertIn(("Premier League","Tottenham","spurs"), alias_rows)
            qa_wb.close()
            loaded=load_matches(output)
            source_rows=[r for r in loaded if r["league"]=="Premier League" and
                         (r["home"]=="Tottenham" or r["away"]=="Tottenham")]
            self.assertGreater(len(source_rows),0)
            self.assertTrue(any(r["home_key"]=="spurs" or r["away_key"]=="spurs" for r in source_rows))
            self.assertEqual(manifest["canonical_sha256_before"],manifest["canonical_sha256_after"])

    def test_rejects_unexpected_source_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"canonical.xlsx";history=Path(tmp)/"xgmind.csv";output=Path(tmp)/"xgmind_qa.xlsx"
            self.make_workbook(source);self.make_dataset(history)
            rows=list(csv.DictReader(history.open(encoding="utf-8-sig")))
            rows[0]["data_provider"]="https://other.example"
            with history.open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,"Unexpected XGMind data_provider"):
                prepare(source,history,output)


if __name__=="__main__":
    unittest.main()
