#!/usr/bin/env python3
"""Upload normalized PitchAPI xG rows to a private Supabase project.

Requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in the environment.
Never pass or print credentials on the command line.
"""
from __future__ import annotations
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

def request(url, key, method, path, payload=None, query=None, prefer=None):
    target = url.rstrip("/") + "/rest/v1/" + path
    if query:
        target += "?" + urllib.parse.urlencode(query)
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "apikey": key,
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    if prefer:
        headers["Prefer"] = prefer
    req = urllib.request.Request(target, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"Supabase HTTP {exc.code} on {path}: {detail}") from exc

def chunks(items, size):
    for i in range(0, len(items), size):
        yield items[i:i+size]

def upload(matches_path: Path, strengths_path: Path, batch_size=250):
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        raise RuntimeError("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY as private environment variables.")
    if not url.startswith("https://"):
        raise RuntimeError("SUPABASE_URL must use HTTPS.")
    matches_doc = json.loads(matches_path.read_text(encoding="utf-8"))
    strengths_doc = json.loads(strengths_path.read_text(encoding="utf-8"))
    if matches_doc.get("schema") != "pitchapi-match-team-xg-v1":
        raise ValueError("Unexpected match xG schema.")
    if strengths_doc.get("schema") != "pitchapi-team-strength-input-v1":
        raise ValueError("Unexpected team strength schema.")
    match_rows = []
    for m in matches_doc.get("matches", []):
        if m.get("xg_complete") is not True:
            continue
        match_rows.append({
            "provider": "pitchapi", "provider_match_id": str(m["match_id"]),
            "league_id": str(m["league_id"]) if m.get("league_id") is not None else None,
            "league": m["league"], "match_date": m.get("date"),
            "kickoff_utc": m.get("time_utc"), "match_status": m["status"],
            "home_team_id": str(m["home_team_id"]), "home_team": m["home_team"],
            "away_team_id": str(m["away_team_id"]), "away_team": m["away_team"],
            "home_xg": m["home_xg"], "away_xg": m["away_xg"],
            "home_shots": m["home_shots"], "away_shots": m["away_shots"],
            "shots_total": m["shots_total"], "observed_at_utc": m["observed_at_utc"],
            "shot_payload_sha256": m["shot_payload_sha256"],
            "match_payload_sha256": m["match_payload_sha256"],
            "xg_complete": True
        })
    strength_rows = []
    for s in strengths_doc.get("team_strength", []):
        if s.get("competition_scope") != "league_only" or s.get("source") != "pitchapi_team_last5":
            continue
        strength_rows.append({
            "provider": "pitchapi", "league": s["league"],
            "team_id": str(s["team_id"]), "team": s["team"],
            "venue": s["venue"], "competition_scope": "league_only",
            "xg_for": s["xg_for"], "xg_against": s["xg_against"],
            "games": s["games"], "observed_at_utc": s["observed_at_utc"],
            "source_snapshot_sha256": s["source_snapshot_sha256"],
            "source_match_ids": [str(x) for x in s["source_match_ids"]],
            "source": "pitchapi_team_last5"
        })
    if not match_rows and not strength_rows:
        raise RuntimeError("No eligible private xG rows to upload.")
    run = request(url, key, "POST", "pitchapi_ingestion_runs",
                  {"source":"pitchapi","status":"started",
                   "match_rows":len(match_rows),"team_strength_rows":len(strength_rows),
                   "rejected_rows":len(matches_doc.get("rejections",[]))+len(strengths_doc.get("rejections",[])),
                   "metadata":{"match_schema":matches_doc["schema"],"team_schema":strengths_doc["schema"]}},
                  prefer="return=representation")
    if not isinstance(run, list) or not run or "id" not in run[0]:
        raise RuntimeError("Could not obtain Supabase ingestion run ID.")
    run_id = run[0]["id"]
    try:
        for batch in chunks(match_rows, batch_size):
            for row in batch: row["ingestion_run_id"] = run_id
            request(url,key,"POST","pitchapi_match_xg",batch,
                    query={"on_conflict":"provider,provider_match_id"},
                    prefer="resolution=merge-duplicates,return=minimal")
        for batch in chunks(strength_rows, batch_size):
            for row in batch: row["ingestion_run_id"] = run_id
            request(url,key,"POST","pitchapi_team_venue_strength",batch,
                    query={"on_conflict":"league,team_id,venue,source_snapshot_sha256"},
                    prefer="resolution=merge-duplicates,return=minimal")
        request(url,key,"PATCH",f"pitchapi_ingestion_runs?id=eq.{run_id}",
                {"status":"completed","completed_at":datetime.now(timezone.utc).isoformat()},
                prefer="return=minimal")
    except Exception:
        try:
            request(url,key,"PATCH",f"pitchapi_ingestion_runs?id=eq.{run_id}",
                    {"status":"failed","completed_at":datetime.now(timezone.utc).isoformat()},
                    prefer="return=minimal")
        except Exception:
            pass
        raise
    return {"run_id":run_id,"matches_upserted":len(match_rows),
            "team_strength_rows_upserted":len(strength_rows)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--matches",required=True)
    ap.add_argument("--team-strength",required=True)
    ap.add_argument("--batch-size",type=int,default=250)
    args=ap.parse_args()
    if not 1 <= args.batch_size <= 500:
        raise SystemExit("--batch-size must be between 1 and 500")
    result=upload(Path(args.matches),Path(args.team_strength),args.batch_size)
    print(json.dumps(result))
if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        raise SystemExit(1)
