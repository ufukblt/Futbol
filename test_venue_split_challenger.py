import tempfile, unittest
from pathlib import Path
from openpyxl import Workbook
from venue_split_challenger import load, evaluate, recent, blend

class VenueSplitTests(unittest.TestCase):
    def workbook(self, rows):
        tmp=tempfile.TemporaryDirectory()
        p=Path(tmp.name)/"mini.xlsx"
        wb=Workbook(); ws=wb.active; ws.title="Mac_Duzeyi"
        ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
        for r in rows: ws.append(r)
        wb.save(p)
        return tmp,p
    def test_load_and_same_day_holdout(self):
        rows=[]
        # Four chronological rounds; predictions on a date must not use results from that date.
        for day in range(1,5):
            rows += [["Test","2026-08-%02d"%day,"A","B",1,0,1.2,0.8],
                     ["Test","2026-08-%02d"%day,"C","D",0,1,0.7,1.1]]
        tmp,p=self.workbook(rows)
        try:
            data=load(p)
            summary,detail=evaluate(data)
            self.assertEqual(len(data),8)
            self.assertEqual(summary["all_venue"]["matches"],2)
            self.assertEqual(summary["venue_split"]["matches"],2)
        finally: tmp.cleanup()
    def test_venue_shrink_falls_back_to_overall(self):
        overall=(2.0,1.0,5)
        self.assertEqual(blend((2.0,1.0,0),overall)[:2],(2.0,1.0))
    def test_recent_uses_last_five(self):
        records=[{"for":float(i),"against":float(i),"venue":"home"} for i in range(7)]
        self.assertEqual(recent(records)[0],4.0)
if __name__=="__main__": unittest.main()
