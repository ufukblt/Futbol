import csv, json, tempfile, unittest
from datetime import date
from pathlib import Path
from openpyxl import Workbook
from create_prospective_locks import merge_recent_open_matchday_results, history_before_fixture, create_locks
from offline_model_engine import team_history_freshness
from datetime import datetime, timezone

class RecentFormHistoryTests(unittest.TestCase):
    def make_workbook(self, root):
        path=Path(root)/"canonical.xlsx"
        wb=Workbook()
        ws=wb.active; ws.title="Mac_Duzeyi"
        ws.append(["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"])
        ws.append(["Premier League",date(2026,11,21),"Arsenal","Chelsea",2,1,1.4,0.8])
        al=wb.create_sheet("Takim_Adi_Denetimi")
        al.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak"])
        al.append(["Premier League","Arsenal","arsenal","Open Matchday"])
        al.append(["Premier League","Chelsea","chelsea","Open Matchday"])
        al.append(["Premier League","Man Utd","manchester united","Open Matchday"])
        al.append(["Premier League","Spurs","tottenham hotspur","Open Matchday"])
        wb.save(path)
        return path

    def test_adds_only_completed_results_and_keeps_xg_null(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); workbook=self.make_workbook(root)
            snap=root/"data_snapshots"/"20261213T140000Z"; snap.mkdir(parents=True)
            csv_path=snap/"results.csv"
            with csv_path.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=["date","home","away","ft_home","ft_away"])
                w.writeheader()
                w.writerow({"date":"2026-12-10","home":"Man Utd","away":"Spurs","ft_home":"2","ft_away":"0"})
                w.writerow({"date":"2026-12-13","home":"Arsenal","away":"Chelsea","ft_home":"","ft_away":""})
                w.writerow({"date":"2026-12-20","home":"Man Utd","away":"Spurs","ft_home":"9","ft_away":"0"})
            manifest=root/"open.json"
            manifest.write_text(json.dumps({"records":[{"dataset":"results","status":"FETCHED","league":"Premier League",
                "snapshot_dir":"20261213T140000Z","file":"results.csv","sha256":"a"*64}]}))
            base=[{"league":"Premier League","date":date(2026,11,21),"home":"Arsenal","away":"Chelsea",
                   "home_key":"arsenal","away_key":"chelsea","hg":2,"ag":1,"hxg":1.4,"axg":0.8}]
            merged,stats=merge_recent_open_matchday_results(base,workbook,manifest,root=root)
            self.assertEqual(len(merged),2)
            recent=next(x for x in merged if x["home"]=="Man Utd")
            self.assertEqual(recent["hg"],2); self.assertIsNone(recent["hxg"])
            self.assertEqual(stats["recent_completed_rows_added"],1)

    def test_freshness_is_measured_at_information_cutoff_not_future_kickoff(self):
        rows=[{"league":"Premier League","date":date(2026,12,9),"home":"Arsenal","away":"Chelsea",
               "home_key":"arsenal","away_key":"chelsea"}]
        as_of=date(2026,12,14)
        future_kickoff=date(2027,1,3)
        at_cutoff=team_history_freshness(rows,"Premier League","arsenal","chelsea",as_of,14)
        at_future_kickoff=team_history_freshness(rows,"Premier League","arsenal","chelsea",future_kickoff,14)
        self.assertTrue(at_cutoff["fresh"])
        self.assertFalse(at_future_kickoff["fresh"])
        self.assertEqual(at_cutoff["home"]["age_days"],5)

    def test_legacy_noncommercial_unverified_source_route_is_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            workbook=Path(tmp)/"present.xlsx"
            workbook.write_bytes(b"private workbook placeholder; guard must run before parsing")
            result=create_locks(
                workbook=workbook,
                reconciliation_path=Path(tmp)/"missing-reconciliation.json",
                espn_path=Path(tmp)/"missing-espn.json",
                open_manifest_path=Path(tmp)/"missing-open.json",
                now=datetime(2026,12,17,tzinfo=timezone.utc),
            )
        self.assertEqual(result["status"],"HELD")
        self.assertEqual(result["created"],0)
        self.assertEqual(result["created_records"],[])
        self.assertFalse(result["commercial_lock_creation_enabled"])
        self.assertTrue(result["historical_locks_preserved"])

    def test_same_day_history_is_excluded(self):
        rows=[{"date":date(2026,12,12)},{"date":date(2026,12,13)}]
        kickoff=datetime(2026,12,13,16,30,tzinfo=timezone.utc)
        prior=history_before_fixture(rows,kickoff)
        self.assertEqual([x["date"] for x in prior],[date(2026,12,12)])

if __name__=="__main__":
    unittest.main()
