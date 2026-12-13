#!/usr/bin/env python3
"""Import OpenPlay's CC-BY-4.0 historical team-match xG as a separate provider stream."""
import hashlib, json, os, pathlib, urllib.request, urllib.error, datetime
import pandas as pd

TAG="data-v0.1.0"
BASE="https://github.com/nlbair/openplay/releases/download/"+TAG
OUT=pathlib.Path("/tmp/openplay-import"); OUT.mkdir(exist_ok=True)
def get(url, accept="application/vnd.github+json", extra_headers=None):
    headers={"Accept":accept,"User-Agent":"Futbol-xG-ingestor"}
    if extra_headers: headers.update(extra_headers)
    req=urllib.request.Request(url,headers=headers)
    with urllib.request.urlopen(req,timeout=180) as r: return r.read()
# Use authenticated GitHub release API (Actions GITHUB_TOKEN) to avoid
# anonymous API rate limits and resolve the exact asset API URLs.
release_list=json.loads(get("https://api.github.com/repos/nlbair/openplay/releases?per_page=100",
                      extra_headers={"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"]}))
release=next((r for r in release_list if r.get("tag_name")==TAG),None)
if release is None: raise SystemExit("RELEASE_TAG_NOT_FOUND_IN_API:"+TAG)
assets={a["name"]:a["url"] for a in release.get("assets",[])}
required=["checksums.json","matches.parquet","team_match_stats.parquet","data_issues.csv"]
missing=[n for n in required if n not in assets]
if missing: raise SystemExit("RELEASE_ASSETS_MISSING:"+",".join(missing))
for name in required:
    (OUT/name).write_bytes(get(assets[name],"application/octet-stream",
        {"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"]}))
checks=json.loads((OUT/"checksums.json").read_text())
for name in ["matches.parquet","team_match_stats.parquet"]:
    expected=checks[name]["sha256"]
    actual=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
    if actual!=expected: raise SystemExit("SHA256_MISMATCH:"+name)
match=pd.read_parquet(OUT/"matches.parquet")
team=pd.read_parquet(OUT/"team_match_stats.parquet")
issues=pd.read_csv(OUT/"data_issues.csv")
codes={"eng","esp","ita","ger","fra"}
bad=set(issues.loc[issues.in_v1_scope==True,"match_id"].astype(str))
match=match[(match.comp.astype(str).isin(codes)) & (match.in_v1_scope==True) & (match.status_code==6) & (match.score_matches_events==True) & (~match.match_id.astype(str).isin(bad))].copy()
team=team[(team.comp.astype(str).isin(codes))].copy()
# Strict match key: provider match id + competition + season. No fuzzy team-name matching.
key=["match_id","comp","season"]
joined=team.merge(match[key+["date","home_team_id","home_team","away_team_id","away_team","xg_model","url","scraped_at","score_matches_events"]],on=key,how="inner",validate="many_to_one")
joined=joined[joined.side.isin(["home","away"])].copy()
rows=[]
for (mid,comp,season),grp in joined.groupby(["match_id","comp","season"],sort=False):
    if len(grp)!=2 or set(grp.side)!={"home","away"}: continue
    h=grp[grp.side=="home"].iloc[0]; a=grp[grp.side=="away"].iloc[0]
    vals=[h.xg,a.xg,h.npxg,a.npxg]
    if pd.isna(h.xg) or pd.isna(a.xg) or float(h.xg)<0 or float(a.xg)<0: continue
    if str(h.team_id)!=str(a.opponent_id) or str(a.team_id)!=str(h.opponent_id): 
        # opponent ids must cross-check, do not infer from names
        continue
    rows.append({
      "provider_match_id":str(mid),"competition_code":str(h.comp),"season_code":str(h.season),
      "match_date":str(pd.Timestamp(h.date).date()),
      "home_team_id":str(h.team_id),"home_team":str(match.loc[(match.match_id==mid)&(match.comp==comp)&(match.season==season),"home_team"].iloc[0]),
      "away_team_id":str(a.team_id),"away_team":str(match.loc[(match.match_id==mid)&(match.comp==comp)&(match.season==season),"away_team"].iloc[0]),
      "home_xg":float(h.xg),"away_xg":float(a.xg),
      "home_npxg":None if pd.isna(h.npxg) else float(h.npxg),
      "away_npxg":None if pd.isna(a.npxg) else float(a.npxg),
      "home_shots":int(h.shots),"away_shots":int(a.shots),
      "source_xg_model":str(match.loc[(match.match_id==mid)&(match.comp==comp)&(match.season==season),"xg_model"].iloc[0]),
      "source_url":str(match.loc[(match.match_id==mid)&(match.comp==comp)&(match.season==season),"url"].iloc[0]),
      "source_scraped_at":str(match.loc[(match.match_id==mid)&(match.comp==comp)&(match.season==season),"scraped_at"].iloc[0]),
      "source_snapshot_sha256":hashlib.sha256((checks["matches.parquet"]["sha256"]+checks["team_match_stats.parquet"]["sha256"]).encode()).hexdigest(),
      "score_matches_events":bool(h.score_matches_events and a.score_matches_events)
    })
if not rows: raise SystemExit("NO_VALID_OPENPLAY_MATCH_ROWS")
# OIDC short-lived token for the dedicated Edge Function.
token=os.environ["OPENPLAY_OIDC_TOKEN"]
url="https://lkxrcrwvcloqdlwyvbdv.supabase.co/functions/v1/openplay-github-ingest"
headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"}
sent=0
for start in range(0,len(rows),500):
    body={"schema":"openplay-match-team-xg-v1","release_tag":TAG,"attribution":"openplay (Noah Bair)","license":"CC-BY-4.0","matches":rows[start:start+500]}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers,method="POST")
    with urllib.request.urlopen(req,timeout=120) as r:
        result=json.loads(r.read().decode())
        sent+=result.get("upserted",0)
print(json.dumps({"status":"completed","release":TAG,"matches_prepared":len(rows),"matches_upserted":sent,
 "competitions":sorted(set(x["competition_code"] for x in rows)),
 "seasons":sorted(set(x["season_code"] for x in rows)),
 "files_sha256":{n:checks[n]["sha256"] for n in ["matches.parquet","team_match_stats.parquet"]},
 "license":"CC-BY-4.0","attribution":"openplay (Noah Bair)"}))
if sent!=len(rows): raise SystemExit("UPSERT_COUNT_MISMATCH")
