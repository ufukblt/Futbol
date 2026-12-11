import csv, hashlib, json, tempfile, unittest
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import Workbook, load_workbook
from supplemental_results import load_supplemental_results

class SupplementalResultsTests(unittest.TestCase):
    def setup_files(self, root, score="2,1"):
        wb=Workbook(); ws=wb.active; ws.title="Takim_Adi_Denetimi"
        ws.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak"])
        ws.append(["Premier League","Arsenal","arsenal","Open Matchday"])
        ws.append(["Premier League","Chelsea","chelsea","Open Matchday"])
        wp=root/"teams.xlsx"; wb.save(wp)
        folder=root/"snap"; folder.mkdir()
        data=("date,home,away,ft_home,ft_away\n2026-12-05,Arsenal,Chelsea,"+score+"\n").encode()
        (folder/"results.csv").write_bytes(data)
        rec={"league":"Premier League","dataset":"results","status":"FETCHED","snapshot_dir":"snap","file":"results.csv","sha256":hashlib.sha256(data).hexdigest()}
        manifest={"created_at_utc":"2026-12-11T10:00:00+00:00","records":[rec]}
        mp=root/"latest.json"; mp.write_text(json.dumps(manifest))
        base=[{"league":"Premier League","date":date(2026,11,20),"home":"Arsenal","away":"Chelsea","home_key":"arsenal","away_key":"chelsea","hg":1,"ag":0}]
        return wp,mp,base
    def test_adds_form_only_recent_result(self):
        with tempfile.TemporaryDirectory() as d:
            wp,mp,base=self.setup_files(Path(d))
            r=load_supplemental_results(wp,mp,base,now=datetime(2026,12,11,11,tzinfo=timezone.utc))
            self.assertEqual(r["status"],"OK"); self.assertEqual(r["counts"]["added"],1)
            self.assertIsNone(r["records"][0]["hxg"])
    def test_stale_manifest_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            wp,mp,base=self.setup_files(Path(d))
            r=load_supplemental_results(wp,mp,base,now=datetime(2026,12,12,0,tzinfo=timezone.utc))
            self.assertEqual(r["reason"],"STALE_RESULTS_MANIFEST")
    def test_future_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            wp,mp,base=self.setup_files(Path(d))
            obj=json.loads(mp.read_text()); obj["created_at_utc"]="2026-12-11T12:00:00+00:00"; mp.write_text(json.dumps(obj))
            r=load_supplemental_results(wp,mp,base,now=datetime(2026,12,11,11,tzinfo=timezone.utc))
            self.assertEqual(r["reason"],"FUTURE_RESULTS_MANIFEST_TIMESTAMP")
    def test_conflicting_source_alias_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            wp,mp,base=self.setup_files(Path(d))
            wb=load_workbook(wp); wb.active.append(["Premier League","Arsenal","arsenal-alias","Open Matchday"]); wb.save(wp)
            r=load_supplemental_results(wp,mp,base,now=datetime(2026,12,11,11,tzinfo=timezone.utc))
            self.assertEqual(r["reason"],"CONFLICTING_TEAM_ALIAS_CROSSWALK")
    def test_conflicting_canonical_score_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            wp,mp,base=self.setup_files(Path(d),"2,1")
            base[0]["date"]=date(2026,12,5)
            r=load_supplemental_results(wp,mp,base,now=datetime(2026,12,11,11,tzinfo=timezone.utc))
            self.assertEqual(r["reason"],"CANONICAL_RESULT_SCORE_CONFLICT")
if __name__=="__main__": unittest.main()
