#!/usr/bin/env python3
"""Import OpenPlay CC-BY-4.0 historical match xG; never authenticate to upstream."""
import hashlib, json, os, pathlib, re, urllib.request, urllib.error
import pandas as pd

TAG = "data-v0.1.0"
REPO = "nlbair/openplay"
OUT = pathlib.Path("/tmp/openplay-import")
OUT.mkdir(exist_ok=True)

def get(url, accept="*/*", token=None):
    headers={"User-Agent":"openplay-python","Accept":accept}
    if token:
        headers["Authorization"]="Bearer "+token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=240) as response:
            data = response.read()
            if not data:
                raise RuntimeError("EMPTY_RESPONSE")
            return data
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP_{e.code}:{url}") from e

required = ["checksums.json", "matches.parquet", "team_match_stats.parquet", "data_issues.csv"]
# Follow the upstream openplay-py implementation: resolve release asset API
# URLs first, then download each asset with application/octet-stream and the
# workflow's read-only GitHub token. This is the documented authenticated path.
github_token=os.environ.get("GITHUB_TOKEN")
release_api=f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}"
try:
    release=json.loads(get(release_api,"application/vnd.github+json",github_token).decode("utf-8"))
    asset_urls={a["name"]:a["url"] for a in release.get("assets",[])}
except Exception as exc:
    raise SystemExit("OPENPLAY_RELEASE_METADATA_FAILED:"+str(exc)) from exc

for name in required:
    if name not in asset_urls:
        raise SystemExit("OPENPLAY_RELEASE_ASSET_MISSING:"+name)
    print("DOWNLOADING_ASSET:" + name, flush=True)
    try:
        payload = get(asset_urls[name], "application/octet-stream", github_token)
    except Exception as exc:
        raise SystemExit("ASSET_DOWNLOAD_FAILED:" + name + ":" + str(exc)) from exc
    (OUT / name).write_bytes(payload)

checks = json.loads((OUT / "checksums.json").read_text())
for name in ["matches.parquet", "team_match_stats.parquet", "data_issues.csv"]:
    expected = checks[name]["sha256"]
    actual = hashlib.sha256((OUT / name).read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit("SHA256_MISMATCH:" + name)

match = pd.read_parquet(OUT / "matches.parquet")
team = pd.read_parquet(OUT / "team_match_stats.parquet")
issues = pd.read_csv(OUT / "data_issues.csv")
codes = {"eng", "esp", "ita", "ger", "fra"}
bad = set(issues.loc[issues.in_v1_scope == True, "match_id"].astype(str))
match = match[(match.comp.astype(str).isin(codes)) & (match.in_v1_scope == True) &
              (match.status_code == 6) & (match.score_matches_events == True) &
              (~match.match_id.astype(str).isin(bad))].copy()
team = team[team.comp.astype(str).isin(codes)].copy()
key = ["match_id", "comp", "season"]
joined = team.merge(match[key + ["date", "home_team_id", "home_team", "away_team_id",
                                  "away_team", "xg_model", "url", "scraped_at",
                                  "score_matches_events"]],
                    on=key, how="inner", validate="many_to_one")
joined = joined[joined.side.isin(["home", "away"])].copy()
rows = []
for (mid, comp, season), grp in joined.groupby(key, sort=False):
    if len(grp) != 2 or set(grp.side) != {"home", "away"}:
        continue
    h = grp[grp.side == "home"].iloc[0]
    a = grp[grp.side == "away"].iloc[0]
    if pd.isna(h.xg) or pd.isna(a.xg) or float(h.xg) < 0 or float(a.xg) < 0:
        continue
    if str(h.team_id) != str(a.opponent_id) or str(a.team_id) != str(h.opponent_id):
        continue
    m = match.loc[(match.match_id == mid) & (match.comp == comp) & (match.season == season)].iloc[0]
    rows.append({
        "provider_match_id": str(mid), "competition_code": str(comp), "season_code": str(season),
        "match_date": str(pd.Timestamp(h.date).date()),
        "home_team_id": str(h.team_id), "home_team": str(m.home_team),
        "away_team_id": str(a.team_id), "away_team": str(m.away_team),
        "home_xg": float(h.xg), "away_xg": float(a.xg),
        "home_npxg": None if pd.isna(h.npxg) else float(h.npxg),
        "away_npxg": None if pd.isna(a.npxg) else float(a.npxg),
        "home_shots": int(h.shots), "away_shots": int(a.shots),
        "source_xg_model": str(m.xg_model), "source_url": str(m.url),
        "source_scraped_at": str(m.scraped_at),
        "source_snapshot_sha256": hashlib.sha256(
            (checks["matches.parquet"]["sha256"] + checks["team_match_stats.parquet"]["sha256"]).encode()
        ).hexdigest(),
        "score_matches_events": bool(h.score_matches_events and a.score_matches_events)
    })
if not rows:
    raise SystemExit("NO_VALID_OPENPLAY_MATCH_ROWS")
token = os.environ["OPENPLAY_OIDC_TOKEN"]
endpoint = "https://lkxrcrwvcloqdlwyvbdv.supabase.co/functions/v1/openplay-github-ingest"
headers = {"Authorization":"Bearer " + token, "Content-Type":"application/json"}
sent = 0
for start in range(0, len(rows), 500):
    body = {"schema":"openplay-match-team-xg-v1","release_tag":TAG,
            "attribution":"openplay (Noah Bair)","license":"CC-BY-4.0",
            "matches":rows[start:start+500]}
    req = urllib.request.Request(endpoint, data=json.dumps(body).encode(),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=120) as response:
        result = json.loads(response.read().decode())
        sent += result.get("upserted", 0)
print(json.dumps({"status":"completed","release":TAG,"matches_prepared":len(rows),
                  "matches_upserted":sent,
                  "competitions":sorted({x["competition_code"] for x in rows}),
                  "seasons":sorted({x["season_code"] for x in rows}),
                  "files_sha256":{n:checks[n]["sha256"] for n in
                                  ["matches.parquet","team_match_stats.parquet","data_issues.csv"]},
                  "license":"CC-BY-4.0","attribution":"openplay (Noah Bair)"}))
if sent != len(rows):
    raise SystemExit("UPSERT_COUNT_MISMATCH")
