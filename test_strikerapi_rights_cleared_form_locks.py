import csv
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from strikerapi_rights_cleared_form_locks import (
    collect, openfootball_payloads, COSTS, MODEL_SCOPE, MODEL_VERSION
)


class RightsClearedFormLocksTests(unittest.TestCase):
    def make_openfootball_csv(self, path):
        fields=["date","league","home","away","home_goals","away_goals","source","season"]
        expected={"Premier League":380,"La Liga":380,"Bundesliga":306,"Serie A":380,"Ligue 1":306}
        with path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for league,count in expected.items():
                teams=18 if league in ("Bundesliga","Ligue 1") else 20
                pairs=[(h,a) for h in range(teams) for a in range(teams) if h!=a]
                for i,(home,away) in enumerate(pairs[:count]):
                    day=(datetime(2025,8,1,tzinfo=timezone.utc)+timedelta(days=i%280)).date().isoformat()
                    w.writerow({"date":day,"league":league,"home":f"{league} Team {home:02d}",
                                "away":f"{league} Team {away:02d}","home_goals":1+(i%3),
                                "away_goals":i%2,"source":"OpenFootball","season":"2025-26"})

    def games(self, league, now, status):
        names=["Alpha FC","Bravo FC","Charlie FC","Delta FC"]
        if status=="final":
            pairs=[(0,1),(2,3),(0,2),(1,3),(0,3),(1,2)]
            games=[]
            for i,(h,a) in enumerate(pairs):
                day=(now.date()-timedelta(days=6-i)).isoformat()
                games.append({
                    "game_id":f"{league[:2]}F{i}","season":2026,"stage":"Regular Season",
                    "date":day,"starts_at":f"{day}T15:00:00.000Z","status":"final",
                    "home":{"team_id":f"{league[:2]}{h}","name":names[h],"score":1+(i%2)},
                    "away":{"team_id":f"{league[:2]}{a}","name":names[a],"score":i%2},
                })
            return games
        kickoff=(now+timedelta(days=2)).replace(hour=15,minute=0,second=0,microsecond=0)
        return [{
            "game_id":f"{league[:2]}S1","season":2026,"stage":"Regular Season",
            "date":kickoff.date().isoformat(),"starts_at":kickoff.isoformat().replace("+00:00","Z"),
            "status":"scheduled",
            "home":{"team_id":f"{league[:2]}0","name":names[0],"score":None},
            "away":{"team_id":f"{league[:2]}1","name":names[1],"score":None},
        }]

    def fake_caller(self, start_balance=60, paginated=False, stale_headers=False):
        balance={"value":start_balance}
        calls=[]
        now=datetime.now(timezone.utc)
        def caller(endpoint,params,key):
            calls.append((endpoint,params))
            if endpoint=="get_data_status":
                balance["value"]-=COSTS[endpoint]
                return {"data":{"datasets":[]}},200,{"X-Credits-Remaining":str(balance["value"])}
            if endpoint=="list_games":
                balance["value"]-=COSTS[endpoint]
                self.assertEqual(params["limit"],200)
                self.assertNotIn("status",params)
                league=next(k for k,v in {
                    "Premier League":"soccer","La Liga":"laliga","Bundesliga":"bundesliga",
                    "Serie A":"seriea","Ligue 1":"ligue1"}.items() if v==params["league"])
                games=self.games(league,now,"final")+self.games(league,now,"scheduled")
                data={"games":games,"count":len(games),"next_offset":0 if paginated else None}
                reported=balance["value"] + (COSTS[endpoint] if stale_headers else 0)
                return {"data":data},200,{"X-Credits-Remaining":str(reported)}
            raise AssertionError(f"unexpected endpoint {endpoint}")
        return caller,calls,balance,now

    def test_creates_five_league_form_locks_and_keeps_credit_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path=Path(tmp)/"openfootball.csv";out=Path(tmp)/"out"
            self.make_openfootball_csv(csv_path)
            caller,calls,balance,now=self.fake_caller()
            result=collect("key",csv_path,out,max_credits=11,reserve_credits=30,horizon_hours=168,caller=caller)
            self.assertEqual(result["status"],"READY")
            self.assertEqual(result["locks_created"],5)
            self.assertEqual(result["snapshots_prepared"],11)
            self.assertEqual(result["estimated_credits_spent"],11)
            self.assertEqual(result["credits_remaining"],48)
            self.assertGreaterEqual(balance["value"],30)
            self.assertEqual(sum(1 for e,_ in calls if e=="list_games"),5)
            snapshot_files=sorted(out.glob("snapshot_ingest_*.json"))
            self.assertEqual(len(snapshot_files),11)
            self.assertTrue(all(len(json.loads(p.read_text())["snapshots"])==1 for p in snapshot_files))
            locks=json.loads((out/"locks_payload.json").read_text())["locks"]
            self.assertEqual(len(locks),5)
            for item in locks:
                lock=item["lock"]
                self.assertEqual(lock["model_version"],MODEL_VERSION)
                self.assertEqual(lock["data_quality"]["model_scope"],MODEL_SCOPE)
                self.assertTrue(lock["data_quality"]["same_day_history_excluded"])
                self.assertIsNone(lock["predictions"]["xg"])
                self.assertIsNone(lock["predictions"]["harman50"])
                self.assertEqual(len(lock["source_snapshot_ids"]),2)
                self.assertTrue(item["canonical_json"])
                self.assertEqual(lock["source_event_id"].split(":")[0],"strikerapi-2026")

    def test_stale_credit_headers_do_not_replenish_local_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path=Path(tmp)/"openfootball.csv";out=Path(tmp)/"out"
            self.make_openfootball_csv(csv_path)
            caller,calls,balance,_=self.fake_caller(stale_headers=True)
            result=collect("key",csv_path,out,max_credits=11,reserve_credits=30,caller=caller)
            self.assertEqual(result["status"],"READY")
            self.assertEqual(result["credits_remaining"],48)
            self.assertEqual(balance["value"],49)

    def test_stops_before_list_games_when_reserve_would_be_breached(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path=Path(tmp)/"openfootball.csv";out=Path(tmp)/"out"
            self.make_openfootball_csv(csv_path)
            caller,calls,balance,_=self.fake_caller(start_balance=39)
            result=collect("key",csv_path,out,max_credits=11,reserve_credits=30,caller=caller)
            self.assertEqual(result["status"],"STOPPED_RESERVE_PROTECTED")
            self.assertEqual([x[0] for x in calls],["get_data_status"])
            self.assertEqual(balance["value"],38)
            self.assertFalse((out/"locks_payload.json").exists())

    def test_fails_closed_if_list_games_requires_pagination(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path=Path(tmp)/"openfootball.csv";out=Path(tmp)/"out"
            self.make_openfootball_csv(csv_path)
            caller,_,_,_=self.fake_caller(paginated=True)
            with self.assertRaisesRegex(RuntimeError,"PAGINATION_REQUIRED"):
                collect("key",csv_path,out,caller=caller)

    def test_rejects_post_2025_26_openfootball_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path=Path(tmp)/"openfootball.csv"
            self.make_openfootball_csv(csv_path)
            with csv_path.open("a",encoding="utf-8") as f:
                f.write("2026-07-01,Premier League,Alpha FC,Bravo FC,1,0,OpenFootball,2026-27\n")
            with self.assertRaisesRegex(ValueError,"post-2025/26"):
                openfootball_payloads(csv_path)


if __name__=="__main__":
    unittest.main()
