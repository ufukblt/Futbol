#!/usr/bin/env python3
"""Import OpenPlay CC-BY-4.0 historical match xG; never authenticate to upstream."""
import hashlib, json, os, pathlib, re, urllib.request, urllib.error
import pandas as pd

TAG = "data-v0.1.0"
REPO = "nlbair/openplay"
OUT = pathlib.Path("/tmp/openplay-import")
OUT.mkdir(exist_ok=True)

def get(url, accept="*/*"):
    req = urllib.request.Request(url, headers={"User-Agent":"Futbol-xG-ingestor","Accept":accept})
    try:
        with urllib.request.urlopen(req, timeout=240) as response:
            data = response.read()
            if not data:
                raise RuntimeError("EMPTY_RESPONSE")
            return data
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP_{e.code}:{url}") from e

required = ["checksums.json", "matches.parquet", "team_match_stats.parquet", "data_issues.csv"]
# Discover exact asset links from the public release HTML first. This avoids
# the upstream release API, which currently returns 404 to GitHub Actions.
expanded = f"https://github.com/{REPO}/releases/expanded_assets/{TAG}"
html = get(expanded, "text/html").decode("utf-8", "replace")
links = {}
for href in re.findall(r'''href=["']([^"']+)["']''', html):
    clean = href.split("?", 1)[0]
    if "/releases/download/" not in clean:
        continue
    name = clean.rsplit("/", 1)[-1]
    if name:
        links[name] = ("https://github.com" + clean) if clean.startswith("/") else clean

missing = [n for n in required if n not in links]
if missing:
    raise SystemExit("OPENPLAY_RELEASE_ASSETS_NOT_LISTED:" + ",".join(missing) +
                     "; expanded_assets=" + expanded)

for name in required:
    url = links[name]
    print("DOWNLOADING_ASSET:" + name, flush=True)
    try:
        payload = get(url, "application/octet-stream")
    except Exception as first:
        # Retry the documented browser download endpoint with the download
        # query parameter; never pass an unrelated GitHub token upstream.
        try:
            payload = get(url + "?download=1", "application/octet-stream")
        except Exception as second:
            raise SystemExit("ASSET_DOWNLOAD_FAILED:" + name + ":" + str(second)) from first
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
