import tempfile, unittest
from pathlib import Path
from openpyxl import Workbook
from audit_team_history_coverage import audit

class TeamHistoryCoverageTests(unittest.TestCase):
    def test_counts_only_matches_before_fixture_and_preserves_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.xlsx"; w=Workbook(); f=w.active; f.title="22_Kasim_Fikstur"
            f.append(["Lig","Tarih","Saat (kaynak)","Ev Sahibi","Deplasman"])
            f.append(["Bundesliga","2026-11-22","15:30","Team A","Team B"])
            h=w.create_sheet("Takim_Mac_Gecmisi")
            h.append(["Lig","Tarih","Takım","Saha","Takım xG","Rakip xG"])
            for day in range(1,11):
                h.append(["Bundesliga",f"2026-11-{day:02d}","Team A","Ev",1.0,.8])
            h.append(["Bundesliga","2026-11-22","Team B","Dep",1.1,.9])
            w.save(p); r=audit(p,minimum=10)
            a=next(x for x in r["records"] if x["team"]=="Team A")
            b=next(x for x in r["records"] if x["team"]=="Team B")
            self.assertEqual(a["prior_match_count"],10)
            self.assertEqual(a["status"],"PASS")
            self.assertEqual(b["prior_match_count"],0)
            self.assertEqual(b["status"],"INSUFFICIENT_HISTORY_OR_XG")
if __name__=="__main__":unittest.main()
