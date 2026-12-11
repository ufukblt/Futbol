import csv, tempfile, unittest
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import Workbook
from xgmind_cross_source_audit import audit_dataset

class XGMindCrossSourceAuditTests(unittest.TestCase):
    def workbook(self,root):
        wb=Workbook(); ws=wb.active; ws.title="Takim_Adi_Denetimi"
        ws.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak"])
        ws.append(["Premier League","Arsenal","arsenal","Open Matchday"])
        ws.append(["Premier League","Chelsea","chelsea","Open Matchday"])
        ws.append(["Premier League","Manchester United","manchester united","xGTables/Sportmonks"])
        ws.append(["Premier League","Manchester City","man city","xGTables/Sportmonks"])
        m=wb.create_sheet("Mac_Duzeyi")
        m.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
        m.append(["Premier League",date(2026,11,1),"Arsenal","Chelsea",2,1,1.5,.8])
        m.append(["Premier League",date(2026,11,2),"Manchester United","Manchester City",1,0,1.1,.7])
        p=root/"canonical.xlsx"; wb.save(p); return p
    def test_exact_match_scores_compare_xg(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.workbook(Path(d))
            raw=b"match_id,match_date,league,home_team,away_team,home_score,away_score,xg_home,xg_away\na,2026-11-01,Premier League,Arsenal,Chelsea,2,1,1.2,1.0\n"
            r=audit_dataset(p,raw,datetime(2026,12,11,tzinfo=timezone.utc),"abc")
            self.assertEqual(r["counts"]["score_matched"],1)
            self.assertAlmostEqual(r["overall"]["home_xg_mae_vs_canonical"],.3)
    def test_foreign_teams_under_same_league_label_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.workbook(Path(d))
            raw=b"match_id,match_date,league,home_team,away_team,home_score,away_score,xg_home,xg_away\nb,2026-11-01,Bundesliga,Sturm Graz,Red Bull Salzburg,1,0,.9,.2\n"
            r=audit_dataset(p,raw,datetime(2026,12,11,tzinfo=timezone.utc),"abc")
            self.assertEqual(r["counts"]["target_league_rows"],1)
            self.assertEqual(r["counts"]["unmapped_or_foreign_team_rows"],1)
            # A foreign competition must not enter the canonical Bundesliga team set.
    def test_score_conflict_not_used_for_xg_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.workbook(Path(d))
            raw=b"match_id,match_date,league,home_team,away_team,home_score,away_score,xg_home,xg_away\na,2026-11-01,Premier League,Arsenal,Chelsea,3,1,1.2,1.0\n"
            r=audit_dataset(p,raw,datetime(2026,12,11,tzinfo=timezone.utc),"abc")
            self.assertEqual(r["counts"]["score_conflicts"],1)
            self.assertIsNone(r["overall"]["home_xg_mae_vs_canonical"])
if __name__=="__main__": unittest.main()
