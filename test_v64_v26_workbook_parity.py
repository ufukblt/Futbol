import tempfile, unittest
from pathlib import Path
from openpyxl import Workbook
from audit_v26_workbook_parity import audit

class V26WorkbookParityTests(unittest.TestCase):
    def make_book(self,path,sheet,rows):
        wb=Workbook(); ws=wb.active; ws.title=sheet
        for row in rows: ws.append(row)
        wb.save(path)

    def test_matching_workbooks_pass_with_v26_probability_rounding(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            canonical=root/"canonical.xlsx"; v26=root/"v26.xlsx"
            self.make_book(canonical,"Takim_Gucu_Tahminleri",[
                ["Lig","Tarih","Ev","Dep","Score","RefH","RefA","LH","LA","PH","PX","PA","Top","Period"],
                ["Premier League","2026-12-01","A","B","1-0",1,1,1.2,0.8,0.5,0.25,0.25,"1-0","Kontrol"],
            ])
            from audit_v26_workbook_parity import power_calibrate
            p=power_calibrate([0.5,0.25,0.25])
            self.make_book(v26,"Gecmis_Tahminler",[
                ["Lig","Tarih","Ev","Dep","Score","LH","LA","PH","PX","PA","Top","Result","Period"],
                ["Premier League","2026-12-01","A","B","1-0",1.2,0.8,
                 round(p[0]*100,2),round(p[1]*100,2),round(p[2]*100,2),"1-0","1","Kontrol"],
            ])
            result=audit(canonical,v26)
            self.assertEqual(result["status"],"PASS")
            self.assertEqual(result["common_fixture_keys"],1)
            self.assertEqual(result["home_lambda"]["max_abs_difference"],0)

    def test_lambda_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); canonical=root/"canonical.xlsx"; v26=root/"v26.xlsx"
            self.make_book(canonical,"Takim_Gucu_Tahminleri",[
                ["Lig","Tarih","Ev","Dep","Score","RefH","RefA","LH","LA","PH","PX","PA","Top","Period"],
                ["Premier League","2026-12-01","A","B","1-0",1,1,1.2,0.8,0.5,0.25,0.25,"1-0","Kontrol"],
            ])
            from audit_v26_workbook_parity import power_calibrate
            p=power_calibrate([0.5,0.25,0.25])
            self.make_book(v26,"Gecmis_Tahminler",[
                ["Lig","Tarih","Ev","Dep","Score","LH","LA","PH","PX","PA","Top","Result","Period"],
                ["Premier League","2026-12-01","A","B","1-0",1.21,0.8,
                 round(p[0]*100,2),round(p[1]*100,2),round(p[2]*100,2),"1-0","1","Kontrol"],
            ])
            self.assertEqual(audit(canonical,v26)["status"],"FAIL")

if __name__=="__main__": unittest.main()
