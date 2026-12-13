import hashlib,json,tempfile,unittest
from pathlib import Path
import pitchapi_lineup_normalizer as nx

class PitchApiLineupNormalizerTests(unittest.TestCase):
    def make_snapshot(self,root,observed="2026-12-13T12:00:00Z",kickoff="2026-12-14T18:00:00Z"):
        rawdir=root/"raw";rawdir.mkdir()
        starters=lambda prefix:[{"player_id":f"{prefix}{i}","name":f"Player {i}","shirt_number":str(i),
            "position_id":i%4,"pitch_x":0.5,"pitch_y":0.5,"is_captain":i==1} for i in range(1,12)]
        payloads={
          "matches/m_ABC123":{"data":{"id":"m_ABC123","status":"scheduled","date":kickoff[:10],"time_utc":kickoff,
            "league":{"id":"l_4WFCIZ","name":"Premier League"},
            "home_team":{"id":"t_HOME","name":"Home FC"},"away_team":{"id":"t_AWAY","name":"Away FC"}}},
          "matches/m_ABC123/lineups":{"data":{"match_id":"m_ABC123",
            "home":{"formation":"4-3-3","confirmed":False,"lineup_type":"lastStarting11","starters":starters("h"),"subs":[]},
            "away":{"formation":"4-2-3-1","confirmed":True,"starters":starters("a"),"subs":[]}}}
        }
        records=[]
        for key,payload in payloads.items():
            raw=json.dumps(payload,separators=(",",":"),sort_keys=True).encode()
            (rawdir/(key.replace("/","__")+".json")).write_bytes(raw)
            records.append({"source_key":key,"http_status":200,"sha256":hashlib.sha256(raw).hexdigest(),
                            "retrieved_at_utc":observed})
        (root/"manifest.json").write_text(json.dumps({"window":{"from":"2026-12-13","to":"2026-12-15"},"records":records}))

    def test_normalizes_mixed_predicted_and_confirmed_lineups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make_snapshot(root)
            result=nx.normalize(root)
            self.assertEqual(result["lineups_normalized"],1)
            row=result["lineups"][0]
            self.assertEqual(row["lineup_status"],"MIXED")
            self.assertFalse(row["home_confirmed"])
            self.assertTrue(row["away_confirmed"])
            self.assertEqual(len(row["home_starters"]),11)
            self.assertEqual(len(row["away_starters"]),11)
            self.assertEqual(row["home_lineup_type"],"lastStarting11")
            self.assertTrue(row["lineup_payload_sha256"])

    def test_rejects_lineups_observed_after_kickoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make_snapshot(root,observed="2026-12-14T19:00:00Z")
            result=nx.normalize(root)
            self.assertEqual(result["lineups_normalized"],0)
            self.assertEqual(result["rejections"][0]["reason"],"NOT_PRE_KICKOFF")

    def test_rejects_non_unique_or_non_eleven_starters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make_snapshot(root)
            p=root/"raw"/"matches__m_ABC123__lineups.json"
            payload=json.loads(p.read_text())
            payload["data"]["home"]["starters"]=payload["data"]["home"]["starters"][:10]
            raw=json.dumps(payload,separators=(",",":"),sort_keys=True).encode()
            p.write_bytes(raw)
            manifest=json.loads((root/"manifest.json").read_text())
            rec=next(x for x in manifest["records"] if x["source_key"].endswith("/lineups"))
            rec["sha256"]=hashlib.sha256(raw).hexdigest()
            (root/"manifest.json").write_text(json.dumps(manifest))
            result=nx.normalize(root)
            self.assertEqual(result["lineups_normalized"],0)
            self.assertEqual(result["rejections"][0]["reason"],"STARTING_XI_NOT_11_UNIQUE")

if __name__=="__main__":
    unittest.main()
