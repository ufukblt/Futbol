#!/usr/bin/env python3
"""Build private, immutable PitchAPI-only pre-kickoff forecast lock payloads."""
from __future__ import annotations
import argparse, csv, hashlib, json, re, tempfile
from datetime import datetime, timezone
from pathlib import Path
from forecast_locker import lock_forecast

LEAGUE_SLUGS={
    "Premier League":"premier-league","La Liga":"la-liga","Bundesliga":"bundesliga",
    "Serie A":"serie-a","Ligue 1":"ligue-1"
}

def parse_utc(value):
    if not isinstance(value,str) or not value.strip(): return None
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
        if d.tzinfo is None: return None
        return d.astimezone(timezone.utc)
    except Exception:
        return None

def valid_sha(value):
    return isinstance(value,str) and len(value)==64 and all(ch in "0123456789abcdef" for ch in value.lower())

def build_lock_payload(draft_path,fixtures_path,history_path,team_strength_path,now=None,lock_root=None):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None: raise ValueError("now must be timezone-aware")
    now=now.astimezone(timezone.utc)
    draft=json.loads(Path(draft_path).read_text(encoding="utf-8"))
    history=json.loads(Path(history_path).read_text(encoding="utf-8"))
    strength=json.loads(Path(team_strength_path).read_text(encoding="utf-8"))
    if draft.get("schema")!="draft-not-locked": raise ValueError("unsupported draft schema")
    if history.get("schema")!="pitchapi-match-team-xg-v1": raise ValueError("unsupported PitchAPI history schema")
    if strength.get("schema")!="pitchapi-team-strength-input-v1" or strength.get("competition_scope")!="league_only":
        raise ValueError("unsupported or non-league-only PitchAPI feature schema")
    history_sha=hashlib.sha256(Path(history_path).read_bytes()).hexdigest()
    features={(r.get("league"),str(r.get("team_id")),r.get("venue")):r for r in strength.get("team_strength",[])}
    fixtures={}
    with Path(fixtures_path).open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            key=(row.get("league"),row.get("date"),row.get("home"),row.get("away"))
            if key in fixtures: raise ValueError("duplicate reconciled fixture identity")
            fixtures[key]=row
    locks=[]; skipped=[]
    root=Path(lock_root) if lock_root else Path(tempfile.mkdtemp(prefix="pitchapi-locks-"))
    root.mkdir(parents=True,exist_ok=True)
    for forecast in draft.get("forecasts",[]):
        league=forecast.get("league"); home=forecast.get("home"); away=forecast.get("away"); day=forecast.get("date")
        fixture=fixtures.get((league,day,home,away))
        def skip(reason):
            skipped.append({"league":league,"date":day,"home":home,"away":away,"reason":reason})
        if fixture is None:
            skip("FIXTURE_NOT_IN_RECONCILIATION"); continue
        if forecast.get("data_status")!="READY" or not forecast.get("history_freshness",{}).get("fresh"):
            skip("MODEL_NOT_READY_OR_STALE_HISTORY"); continue
        if forecast.get("provider_xg_status") not in ("ELIGIBLE","PITCHAPI_HISTORY_ASOF_ELIGIBLE"):
            skip("PITCHAPI_XG_NOT_ELIGIBLE"); continue
        if forecast.get("asof_filter",{}).get("status")!="ASOF_FILTERED":
            skip("POINT_IN_TIME_FILTER_NOT_PASSED"); continue
        preds=forecast.get("form"),forecast.get("xg"),forecast.get("harman50")
        if not all(isinstance(x,dict) for x in preds):
            skip("THREE_MODEL_TRACKS_NOT_COMPLETE"); continue
        if forecast.get("xg",{}).get("input_source")!="pitchapi_team_last5":
            skip("XG_FEATURE_SOURCE_NOT_PITCHAPI_VENUE_LAST5"); continue
        cutoff=parse_utc(forecast.get("input_cutoff_utc"))
        kickoff=parse_utc(forecast.get("kickoff_utc"))
        if cutoff is None or kickoff is None or cutoff>=now or now>=kickoff:
            skip("INVALID_CUTOFF_OR_KICKOFF_ORDER"); continue
        hours=(kickoff-now).total_seconds()/3600
        if hours<=0 or hours>48:
            skip("KICKOFF_OUTSIDE_48_HOUR_LOCK_WINDOW"); continue
        if (now-cutoff).total_seconds()>12*3600:
            skip("INPUT_SNAPSHOT_OLDER_THAN_12_HOURS"); continue
        provenance=forecast.get("history_provenance") or {}
        normalized_hash=provenance.get("normalized_history_file_sha256")
        league_hash=provenance.get("league_history_source_hash_manifest_sha256")
        fixture_hash=fixture.get("fixture_reconciliation_sha256")
        xg=forecast.get("xg") or {}
        xg_hashes=xg.get("source_snapshot_ids")
        if normalized_hash!=history_sha:
            skip("NORMALIZED_HISTORY_FILE_HASH_MISMATCH"); continue
        if not all(valid_sha(x) for x in (normalized_hash,league_hash,fixture_hash)) or not isinstance(xg_hashes,list) or len(xg_hashes)!=2 or not all(valid_sha(x) for x in xg_hashes):
            skip("SOURCE_HASH_PROVENANCE_INCOMPLETE"); continue
        home_id=str(fixture.get("home_team_id") or "")
        away_id=str(fixture.get("away_team_id") or "")
        hf=features.get((league,home_id,"home")); af=features.get((league,away_id,"away"))
        if not hf or not af or hf.get("source_snapshot_sha256")!=xg_hashes[0] or af.get("source_snapshot_sha256")!=xg_hashes[1]:
            skip("VENUE_FEATURE_HASH_OR_TEAM_ID_MISMATCH"); continue
        feature_obs=[parse_utc(hf.get("observed_at_utc")),parse_utc(af.get("observed_at_utc"))]
        if any(x is None or x>cutoff or (cutoff-x).total_seconds()>168*3600 for x in feature_obs):
            skip("VENUE_FEATURES_NOT_ASOF_OR_STALE"); continue
        event_id=str(fixture.get("espn_event_id") or "").strip()
        if not event_id.isdigit():
            skip("MISSING_OR_INVALID_ESPN_EVENT_ID"); continue
        forecast_id=f"{LEAGUE_SLUGS.get(league,'unknown')}-{event_id}"
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}",forecast_id):
            skip("INVALID_CANONICAL_FORECAST_ID"); continue
        source_ids=[
            f"pitchapi_normalized_history:{normalized_hash}",
            f"pitchapi_league_history_manifest:{league_hash}",
            f"pitchapi_home_venue_last5:{xg_hashes[0]}",
            f"pitchapi_away_venue_last5:{xg_hashes[1]}",
            f"fixture_reconciliation:{fixture_hash}"
        ]
        created=now.isoformat().replace("+00:00","Z")
        quality={
            "xg_team_feature_source":"PITCHAPI_ONLY_LAST5_VENUE_SPECIFIC",
            "xg_history_source":"PITCHAPI_SHOT_EXPECTED_GOALS_ONLY",
            "form_history_source":"PITCHAPI_MATCH_SUMMARY_ONLY",
            "history_source_type":"pitchapi_only",
            "history_freshness":forecast.get("history_freshness"),
            "asof_filter":forecast.get("asof_filter"),
            "history_provenance":provenance,
            "pitchapi_source_window":history.get("source_window"),
            "pitchapi_matches_normalized":history.get("matches_normalized"),
            "npxg_complete_history_matches":sum(1 for m in history.get("matches",[]) if m.get("npxg_complete") is True),
            "home_venue_npxg_complete":bool(hf.get("npxg_complete")),
            "away_venue_npxg_complete":bool(af.get("npxg_complete")),
            "feature_window_last_n":strength.get("window_last_n"),
            "feature_minimum_games":strength.get("minimum_games"),
            "lineups":"NOT_VERIFIED",
            "injuries":"NOT_VERIFIED",
            "odds":"NOT_USED",
            "referee":"NOT_VERIFIED",
            "historical_pit_backtest":"NOT_EVALUATED_NO_HISTORICAL_POINT_IN_TIME_CAPTURE",
            "provider_rights_note":"Internal model use only; provider has not granted a licensed betting-feed integration."
        }
        payload={
            "forecast_id":forecast_id,
            "source_event_id":event_id,
            "league":league,"home":home,"away":away,
            "kickoff_utc":kickoff.isoformat().replace("+00:00","Z"),
            "input_cutoff_utc":cutoff.isoformat().replace("+00:00","Z"),
            "created_at_utc":created,
            "model_version":"pitchapi-only-form-xg-harman50-v1",
            "predictions":{"form":forecast["form"],"xg":forecast["xg"],"harman50":forecast["harman50"]},
            "source_snapshot_ids":source_ids,
            "data_quality":quality
        }
        try:
            record=lock_forecast(payload,now=now,root=root)
            locks.append(record)
        except (ValueError,FileExistsError) as exc:
            skip("LOCK_VALIDATION:"+str(exc))
    return {"schema":"pitchapi-forecast-locks-v1","created_at_utc":now.isoformat().replace("+00:00","Z"),
            "locks":locks,"skipped":len(skipped),"skipped_records":skipped,
            "summary":{"eligible_locks":len(locks),"skipped_locks":len(skipped),
                       "lock_window_hours":48,"source":"PitchAPI_only"}}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--draft",required=True)
    p.add_argument("--fixtures",required=True)
    p.add_argument("--history",required=True)
    p.add_argument("--team-strength",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    payload=build_lock_payload(a.draft,a.fixtures,a.history,a.team_strength)
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(payload["summary"],ensure_ascii=False))
    if payload["locks"]:
        print("LOCK_PAYLOAD_READY")
    else:
        print("NO_ELIGIBLE_LOCKS")

if __name__=="__main__":
    main()
