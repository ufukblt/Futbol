#!/usr/bin/env python3
"""Import XG Mind's CC-BY-4.0 public historical match xG archive separately."""
import csv, hashlib, io, json, os, urllib.request, datetime

SOURCE_REPO="ddzyx/xgmind-football-xg-dataset"
SOURCE_PATH="data/european_football_xg_matches.csv"
ALLOWED={"Premier League","La Liga","Serie A","Bundesliga","Ligue 1"}
def get(url, accept="application/octet-stream"):
    req=urllib.request.Request(url,headers={"User-Agent":"Futbol-xG-ingestor","Accept":accept})
    with urllib.request.urlopen(req,timeout=180) as r: return r.read()
def get_json(url):
    return json.loads(get(url,"application/vnd.github+json"))
# Resolve the latest commit touching the source file, then fetch the immutable commit URL.
commits=get_json(f"https://api.github.com/repos/{SOURCE_REPO}/commits?path={SOURCE_PATH}&per_page=1")
if not commits or not commits[0].get("sha"): raise SystemExit("SOURCE_COMMIT_NOT_FOUND")
source_commit_sha=commits[0]["sha"]
source_commit_record=commits[0].get("commit") or {}
source_updated_at=(source_commit_record.get("committer") or {}).get("date") or (source_commit_record.get("author") or {}).get("date")
if not source_updated_at: raise SystemExit("SOURCE_COMMIT_DATE_MISSING")
try:
    parsed_source_updated_at=datetime.datetime.fromisoformat(source_updated_at.replace("Z","+00:00"))
    if parsed_source_updated_at.tzinfo is None: raise ValueError("SOURCE_COMMIT_DATE_NOT_TIMEZONE_AWARE")
    source_updated_at=parsed_source_updated_at.astimezone(datetime.timezone.utc).isoformat().replace("+00:00","Z")
except ValueError as exc:
    raise SystemExit("SOURCE_COMMIT_DATE_INVALID") from exc
metadata=get_json(f"https://api.github.com/repos/{SOURCE_REPO}/contents/{SOURCE_PATH}?ref={source_commit_sha}")
source_git_blob_sha=str(metadata.get("sha") or "")
if len(source_git_blob_sha)!=40 or any(c not in "0123456789abcdef" for c in source_git_blob_sha):
    raise SystemExit("SOURCE_GIT_BLOB_SHA_INVALID")
SOURCE=f"https://raw.githubusercontent.com/{SOURCE_REPO}/{source_commit_sha}/{SOURCE_PATH}"
raw=get(SOURCE)
sha=hashlib.sha256(raw).hexdigest()
computed_git_blob_sha=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\x00"+raw).hexdigest()
if computed_git_blob_sha!=source_git_blob_sha:
    raise SystemExit(f"GIT_BLOB_SHA_MISMATCH:{computed_git_blob_sha}:{source_git_blob_sha}")
text=raw.decode("utf-8-sig")
reader=csv.DictReader(io.StringIO(text))
def valint(v):
    return int(v) if v not in (None,"") else None
def valfloat(v):
    if v in (None,""): return None
    n=float(v)
    if not __import__("math").isfinite(n) or n < 0: raise ValueError(f"INVALID_XG_VALUE:{v}")
    return n
rows=[]
seen_ids=set()
duplicates=[]
for r in reader:
    if r.get("league") not in ALLOWED: continue
    match_id=str(r.get("match_id") or "").strip()
    if not match_id: raise SystemExit("MISSING_CANONICAL_MATCH_ID")
    if match_id in seen_ids:
        duplicates.append(match_id)
        continue
    seen_ids.add(match_id)
    # Preserve nulls as null; never turn missing values into zero.
    rows.append({
      "match_id":r["match_id"],"match_date":r["match_date"],
      "season_year":valint(r.get("season_year")),"league_code":r.get("league_code"),
      "league":r["league"],"country":r.get("country"),"round":r.get("round"),
      "home_team":r["home_team"],"away_team":r["away_team"],
      "home_score":valint(r.get("home_score")),"away_score":valint(r.get("away_score")),
      "half_home_score":valint(r.get("half_home_score")),"half_away_score":valint(r.get("half_away_score")),
      "xg_home":valfloat(r.get("xg_home")),"xg_away":valfloat(r.get("xg_away")),
      "shots_total_home":valint(r.get("shots_total_home")),"shots_total_away":valint(r.get("shots_total_away")),
      "shots_on_target_home":valint(r.get("shots_on_target_home")),"shots_on_target_away":valint(r.get("shots_on_target_away")),
      "corners_home":valint(r.get("corners_home")),"corners_away":valint(r.get("corners_away")),
      "possession_home":valfloat(r.get("possession_home")),"possession_away":valfloat(r.get("possession_away")),
      "result":r.get("result") or None
    })
if not rows: raise SystemExit("NO_BIG_FIVE_ROWS_FOUND")
if duplicates: raise SystemExit(f"DUPLICATE_CANONICAL_MATCH_IDS:{len(duplicates)}")
league_counts_all={l:sum(1 for x in rows if x["league"]==l) for l in sorted(ALLOWED)}
if any(n==0 for n in league_counts_all.values()): raise SystemExit(f"BIG_FIVE_COVERAGE_GAP:{league_counts_all}")
# Exclude rows without both xG values from the xG archive, but retain count in audit.
eligible=[r for r in rows if r["xg_home"] is not None and r["xg_away"] is not None]
if not eligible: raise SystemExit("NO_COMPLETE_XG_ROWS")
if len(eligible)!=len(rows): raise SystemExit(f"UNEXPECTED_MISSING_XG_ROWS:{len(rows)-len(eligible)}")
token=os.environ["XGMIND_OIDC_TOKEN"]
endpoint="https://lkxrcrwvcloqdlwyvbdv.supabase.co/functions/v1/xgmind-public-archive-ingest"
headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"}
sent=0
for start in range(0,len(eligible),400):
    body={"schema":"xgmind-public-match-xg-v1","snapshot_sha256":sha,
      "source_git_blob_sha":source_git_blob_sha,"source_git_commit_sha":source_commit_sha,
      "source_updated_at":source_updated_at,
      "license":"CC-BY-4.0","attribution":"XG Mind","matches":eligible[start:start+400]}
    req=urllib.request.Request(endpoint,data=json.dumps(body).encode(),headers=headers,method="POST")
    with urllib.request.urlopen(req,timeout=120) as response:
        result=json.loads(response.read().decode()); sent+=result.get("upserted",0)
print(json.dumps({"status":"completed","provider":"xgmind_public_archive",
 "source":SOURCE,"source_git_commit_sha":source_commit_sha,"source_git_blob_sha":source_git_blob_sha,"source_updated_at":source_updated_at,
 "source_sha256":sha,"big_five_rows":len(rows),
 "complete_xg_rows":len(eligible),"missing_xg_rows":len(rows)-len(eligible),
 "upserted":sent,"league_counts":{l:sum(1 for x in eligible if x["league"]==l) for l in sorted(ALLOWED)},
 "license":"CC-BY-4.0","attribution":"XG Mind"}))
if sent!=len(eligible): raise SystemExit("UPSERT_COUNT_MISMATCH")

# Keep this provider isolated from PitchAPI, OpenPlay and the 529-match archive.
