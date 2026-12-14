#!/usr/bin/env python3
import hashlib, json, lzma, os, sqlite3, tempfile, urllib.request
from pathlib import Path
from datetime import datetime, timezone

RELEASE = "11footy-2026-11-10"
BASE = f"https://github.com/fm-devlab/11footy-dataset/releases/download/{RELEASE}/"
ASSETS = {
 "Premier League": ("england.premier-league.db.xz", "a74e735c01a0f6da9b871ade0031573e212ba7f8be0698b29d240921aea0485f"),
 "La Liga": ("spain.la-liga.db.xz", "37337e1195a178c6732775551eefa9ef9f875ceb7fd8fa91ac31174655501d49"),
 "Bundesliga": ("germany.bundesliga.db.xz", "0ad4307cf2e143ac47347fd3544f6b1384d7db78f4ad725828b6e4e4c7f037f0"),
 "Serie A": ("italy.serie-a.db.xz", "bf9179e4ecb44afeea7c434c938730cf5aa714d17286996bafb4ddbe2fcfb09a"),
 "Ligue 1": ("france.ligue-1.db.xz", "d468fb2366677bf48fbbb7e223d84eb7efb0608cb68a6676b641459befb0027a"),
}
def sha256(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()
def one(db, sql, args=()):
 return db.execute(sql,args).fetchone()[0]
def audit_db(path):
 db=sqlite3.connect(f"file:{path}?mode=ro",uri=True)
 tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
 required={"format_version","competitions","seasons","matches","shots","match_players","match_team_sheets","player_absences"}
 missing=sorted(required-tables)
 if missing: raise RuntimeError(f"required tables missing: {missing}")
 meta=[dict(zip([d[0] for d in db.execute("select * from format_version").description],r)) for r in db.execute("select * from format_version")]
 season_rows=[]
 for sid,name,first,last,status,n,n_shot_matches,shot_rows,xg_rows,xg_matches in db.execute("""
  select s.season_id,s.name,s.first_match_on,s.last_match_on,s.status,
         count(distinct m.match_id),
         count(distinct case when sh.shot_rows is not null then m.match_id end),
         sum(coalesce(sh.shot_rows,0)),
         sum(coalesce(sh.xg_rows,0)),
         count(distinct case when coalesce(sh.xg_rows,0)>0 then m.match_id end)
  from seasons s left join matches m on m.season_id=s.season_id
  left join (
    select match_id,count(*) as shot_rows,
           sum(case when xg is not null then 1 else 0 end) as xg_rows
    from shots group by match_id
  ) sh on sh.match_id=m.match_id
  group by s.season_id,s.name,s.first_match_on,s.last_match_on,s.status
  order by s.first_match_on
 """):
  season_rows.append({"season_id":sid,"name":name,"first_match_on":first,"last_match_on":last,"status":status,
   "matches":n,"matches_with_shots":n_shot_matches,"shot_rows":shot_rows,"shots_with_xg":xg_rows,"matches_with_xg":xg_matches})
 total_matches=one(db,"select count(*) from matches")
 min_kickoff=one(db,"select min(kickoff_utc) from matches")
 max_kickoff=one(db,"select max(kickoff_utc) from matches")
 total_shots=one(db,"select count(*) from shots")
 xg_shots=one(db,"select count(*) from shots where xg is not null")
 tracked=one(db,"select count(*) from shots where layer='tracked'")
 tracked_xg=one(db,"select count(*) from shots where layer='tracked' and xg is not null")
 penalties=one(db,"select count(*) from shots where is_penalty=1")
 xg_null=one(db,"select count(*) from shots where xg is null")
 players=one(db,"select count(*) from match_players")
 starters=one(db,"select count(*) from match_players where started=1")
 sheets=one(db,"select count(*) from match_team_sheets")
 absences=one(db,"select count(*) from player_absences")
 absence_cols=[x[1] for x in db.execute("pragma table_info(player_absences)")]
 as_of=datetime.now(timezone.utc).isoformat()
 future_xg_matches=[]
 for row in db.execute("""
  select m.match_id,m.kickoff_utc,m.local_date,m.status,ht.name,at.name,
         count(sh.shot_id),sum(case when sh.xg is not null then 1 else 0 end),
         sum(case when sh.xg is not null and sh.team_id=m.home_team_id then sh.xg else 0 end),
         sum(case when sh.xg is not null and sh.team_id=m.away_team_id then sh.xg else 0 end)
  from matches m
  join shots sh on sh.match_id=m.match_id and sh.xg is not null
  left join teams ht on ht.team_id=m.home_team_id
  left join teams at on at.team_id=m.away_team_id
  where m.kickoff_utc > ?
  group by m.match_id,m.kickoff_utc,m.local_date,m.status,ht.name,at.name
  order by m.kickoff_utc
 """,(as_of,)):
  future_xg_matches.append({"match_id":row[0],"kickoff_utc":row[1],"local_date":row[2],"status":row[3],
   "home_team":row[4],"away_team":row[5],"shot_rows":row[6],"xg_shot_rows":row[7],
   "home_xg":row[8],"away_xg":row[9]})
 result={"as_of_utc":as_of,"format_version":meta,"tables":sorted(tables),"matches":total_matches,"match_date_min":min_kickoff,"match_date_max":max_kickoff,
  "seasons":season_rows,"future_xg_match_count":len(future_xg_matches),"future_xg_matches":future_xg_matches[:30],
  "matches_by_status":[{"status":st,"matches":n} for st,n in db.execute("select status,count(*) from matches group by status order by status")],
  "latest_match_with_shots_utc":one(db,"select max(m.kickoff_utc) from matches m join (select distinct match_id from shots) sh on sh.match_id=m.match_id"),
  "latest_match_with_xg_utc":one(db,"select max(m.kickoff_utc) from matches m join (select distinct match_id from shots where xg is not null) sh on sh.match_id=m.match_id"),
  "latest_nonfuture_xg_match_utc":one(db,"select max(m.kickoff_utc) from matches m join (select distinct match_id from shots where xg is not null) sh on sh.match_id=m.match_id where m.kickoff_utc <= ?",(as_of,)),
  "latest_nonfuture_shot_match_utc":one(db,"select max(m.kickoff_utc) from matches m join (select distinct match_id from shots) sh on sh.match_id=m.match_id where m.kickoff_utc <= ?",(as_of,)),
  "shots":total_shots,"shots_with_xg":xg_shots,"shots_missing_xg":xg_null,
  "tracked_shots":tracked,"tracked_shots_with_xg":tracked_xg,"penalty_shots":penalties,
  "match_player_rows":players,"starter_rows":starters,"team_sheet_rows":sheets,
  "absence_rows":absences,"absence_columns":absence_cols}
 db.close()
 return result

report={"checked_at_utc":datetime.now(timezone.utc).isoformat(),"source":"11footy","release":RELEASE,
 "license":"CC BY-NC 4.0","required_attribution":"11footy",
 "license_gate":"NONCOMMERCIAL_ONLY; no commercial/betting-product deployment approval inferred",
 "raw_data_committed":False,"raw_data_uploaded_to_supabase":False,"leagues":{}}
with tempfile.TemporaryDirectory(prefix="11footy-audit-") as td:
 root=Path(td)
 for league,(name,expected) in ASSETS.items():
  compressed=root/name
  req=urllib.request.Request(BASE+name,headers={"User-Agent":"Futbol-Phase1-Source-Audit/1.0"})
  with urllib.request.urlopen(req,timeout=180) as resp, open(compressed,"wb") as out:
   while True:
    chunk=resp.read(1024*1024)
    if not chunk: break
    out.write(chunk)
  got=sha256(compressed)
  if got!=expected: raise RuntimeError(f"SHA256 mismatch for {name}: {got}")
  dbpath=root/(name[:-3])
  with lzma.open(compressed,"rb") as src, open(dbpath,"wb") as dst:
   while True:
    chunk=src.read(1024*1024)
    if not chunk: break
    dst.write(chunk)
  item=audit_db(dbpath)
  item.update({"asset":name,"compressed_bytes":compressed.stat().st_size,"compressed_sha256":got,
               "sha256_matches_release_metadata":True})
  report["leagues"][league]=item
 report["totals"]={
  "matches":sum(x["matches"] for x in report["leagues"].values()),
  "shots":sum(x["shots"] for x in report["leagues"].values()),
  "shots_with_xg":sum(x["shots_with_xg"] for x in report["leagues"].values()),
  "tracked_shots":sum(x["tracked_shots"] for x in report["leagues"].values()),
  "tracked_shots_with_xg":sum(x["tracked_shots_with_xg"] for x in report["leagues"].values()),
  "match_player_rows":sum(x["match_player_rows"] for x in report["leagues"].values()),
  "starter_rows":sum(x["starter_rows"] for x in report["leagues"].values()),
  "absence_rows":sum(x["absence_rows"] for x in report["leagues"].values())
 }
out=Path(os.environ.get("AUDIT_OUT","reports/11footy_source_audit.json"))
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+"\n",encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
