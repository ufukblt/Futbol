import tempfile, unittest
from pathlib import Path
from openpyxl import Workbook
from audit_canonical_workbook import audit_workbook

class CanonicalAuditTests(unittest.TestCase):
    def build(self,path,rows=None,aliases=None):
        wb=Workbook(); ws=wb.active; ws.title="Mac_Duzeyi"
        ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG","Ev Şut","Dep Şut","Ev İsabetli Şut","Dep İsabetli Şut","Kaynak"])
        default=["Premier League","2026-08-15","Home FC","Away FC",1,0,1.2,.4,10,8,4,2,"source"]
        for row in rows or [default]: ws.append(row)
        a=wb.create_sheet("Takim_Adi_Denetimi"); a.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak"])
        for row in aliases or [["Premier League","Home FC","home","source"],["Premier League","Away FC","away","source"]]: a.append(row)
        c=wb.create_sheet("Mac_Butunlugu_Kontrol"); c.append(["key","team rows","home","away","status","note"]); c.append(["k",2,1,1,"OK",None])
        wb.save(path); wb.close()
    def test_valid_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.xlsx"; self.build(p); before=p.read_bytes(); r=audit_workbook(p)
            self.assertEqual(r["match_rows"],1); self.assertEqual(r["invalid_row_count"],0); self.assertEqual(p.read_bytes(),before)
    def test_duplicate_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.xlsx"; row=["Premier League","2026-08-15","Home FC","Away FC",1,0,1.2,.4,10,8,4,2,"source"]
            self.build(p,[row,row]); self.assertEqual(len(audit_workbook(p)["duplicate_fixture_keys"]),1)
    def test_unmapped_and_bad_xg_stay_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.xlsx"; row=["Premier League","2026-08-15","Home FC","Unknown",1,0,None,-.2,10,8,4,2,"source"]
            r=(self.build(p,[row]) or audit_workbook(p)); self.assertEqual(r["unmapped_team_rows"],1); self.assertEqual(r["xg_missing_or_invalid_match_pairs"],1)
    def test_conflicting_alias(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.xlsx"; aliases=[["Premier League","Home FC","home","a"],["Premier League","Home FC","other","b"],["Premier League","Away FC","away","a"]]
            self.build(p,aliases=aliases); self.assertEqual(audit_workbook(p)["alias_conflict_count"],1)
if __name__=="__main__": unittest.main()
