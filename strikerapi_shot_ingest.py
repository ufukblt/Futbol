#!/usr/bin/env python3
"""Fetch one league-season of StrikerAPI shot-level xG into its isolated table."""
import hashlib, json, os, sys, time, urllib.request, urllib.error

BASE = "https://mcp.strikerapi.com/v1"
EDGE = "https://lkxrcrwvcloqdlwyvbdv.supabase.co/functions/v1/strikerapi-shot-ingest"
LEAGUES = {"epl", "laliga", "seriea", "bundesliga", "ligue1"}

def post(url, payload, headers, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            return json.loads(raw.decode()), {k.lower():v for k,v in response.headers.items()}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:1000]
        raise RuntimeError(f"HTTP_{e.code}:{body}") from e

key = os.environ.get("STRIKERAPI_API_KEY", "").strip()
oidc = os.environ.get("STRIKERAPI_OIDC_TOKEN", "").strip()
league = os.environ.get("STRIKERAPI_LEAGUE", "").strip().lower()
season = int(os.environ.get("STRIKERAPI_SEASON", "2025"))
max_teams = int(os.environ.get("STRIKERAPI_MAX_TEAMS", "20"))
if not key:
    raise SystemExit("MISSING_STRIKERAPI_API_KEY: add the repository secret STRIKERAPI_API_KEY before running.")
if not oidc:
    raise SystemExit("MISSING_STRIKERAPI_OIDC_TOKEN")
if league not in LEAGUES:
    raise SystemExit("INVALID_LEAGUE: choose epl, laliga, seriea, bundesliga or ligue1")
if season < 2001 or season > 2035 or max_teams < 1 or max_teams > 30:
    raise SystemExit("INVALID_SEASON_OR_TEAM_LIMIT")

api_headers = {"x-api-key": key}
teams_result, meta = post(BASE + "/list_teams", {"league":league,"season":season}, api_headers)
teams_data = teams_result.get("data", teams_result)
teams = teams_data.get("teams", [])
if not teams:
    raise SystemExit("NO_TEAMS_RETURNED: verify league/season coverage")
teams = teams[:max_teams]
remaining = meta.get("x-credits-remaining", "unknown")
print(f"LEAGUE={league} SEASON={season} TEAMS={len(teams)} CREDITS_REMAINING_AFTER_TEAM_LIST={remaining}", flush=True)

total_shots = 0
total_upserted = 0
for index, team in enumerate(teams, 1):
    team_id = str(team["team_id"])
    shot_result, shot_meta = post(BASE + "/get_shot_map",
        {"league":league,"season":season,"team":team_id,"include_shots":True},
        api_headers)
    data = shot_result.get("data", shot_result)
    shots = data.get("shots") or []
    if not shots:
        print(f"TEAM_NO_SHOTS:{team.get('abbrev',team_id)}", flush=True)
        continue
    canonical = json.dumps(data, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()
    response_hash = hashlib.sha256(canonical).hexdigest()
    model_version = data.get("model_version")
    for start in range(0, len(shots), 300):
        batch = shots[start:start+300]
        payload = {"schema":"strikerapi-shot-xg-v1","league_code":league,
            "season_year":season,"model_version":model_version,
            "source_response_sha256":response_hash,"shots":batch}
        imported, _ = post(EDGE, payload, {"Authorization":"Bearer "+oidc})
        count = int(imported.get("upserted", 0))
        if imported.get("status") != "completed" or count != len(batch):
            raise RuntimeError("SUPABASE_UPSERT_COUNT_MISMATCH")
        total_upserted += count
    total_shots += len(shots)
    print(f"TEAM_DONE:{index}/{len(teams)}:{team.get('abbrev',team_id)}:shots={len(shots)}:credits_remaining={shot_meta.get('x-credits-remaining','unknown')}", flush=True)
    time.sleep(1.1)

print(json.dumps({"status":"completed","provider":"StrikerAPI","league":league,
    "season":season,"teams_processed":len(teams),"shots_received":total_shots,
    "shots_upserted":total_upserted,"account_credits_remaining":shot_meta.get("x-credits-remaining") if teams else remaining,
    "model_version":model_version if teams and total_shots else None,
    "point_in_time_xg_field":"xg_point_in_time",
    "raw_data_redistribution_allowed":False}, ensure_ascii=False))
if total_shots == 0 or total_upserted != total_shots:
    raise SystemExit("NO_DATA_OR_UPSERT_MISMATCH")
