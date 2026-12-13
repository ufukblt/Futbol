#!/usr/bin/env python3
"""Produce a sanitized, fixture-level PitchAPI coverage report from private raw snapshots."""
import argparse
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def read_payload(record):
    path=Path(record.get("path",""))
    if not path.is_file():
        return None
    try:
        raw=path.read_bytes()
        expected=str(record.get("sha256") or "").lower()
        if expected and hashlib.sha256(raw).hexdigest()!=expected:
            return None
        return json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def payload_data(payload):
    if not isinstance(payload,dict):
        return None
    data=payload.get("data")
    return data if isinstance(data,dict) else None


def extract_shots(payload):
    data=payload_data(payload)
    if data is None:
        return None
    if isinstance(data.get("shots"),list):
        return data["shots"]
    periods=data.get("periods")
    if isinstance(periods,list):
        shots=[]
        for period in periods:
            if isinstance(period,dict) and isinstance(period.get("shots"),list):
                shots.extend(period["shots"])
        return shots
    return None


def lineup_status(payload):
    data=payload_data(payload)
    if data is None:
        return "UNKNOWN"
    sides=[]
    for side in ("home","away"):
        value=data.get(side)
        if not isinstance(value,dict):
            return "UNKNOWN"
        confirmed=value.get("confirmed")
        kind=str(value.get("lineup_type") or value.get("type") or "").casefold()
        if confirmed is True or kind in {"confirmed","official"}:
            sides.append("CONFIRMED")
        elif confirmed is False or kind in {"predicted","probable"}:
            sides.append("PREDICTED")
        else:
            sides.append("UNKNOWN")
    if sides==["CONFIRMED","CONFIRMED"]:
        return "CONFIRMED"
    if "PREDICTED" in sides:
        return "PREDICTED"
    return "UNKNOWN"


def build_coverage_report(manifest_path, cutoff_utc=None):
    manifest_path=Path(manifest_path)
    root=manifest_path.parent
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    cutoff_utc=cutoff_utc or datetime.now(timezone.utc).isoformat()
    cutoff=datetime.fromisoformat(str(cutoff_utc).replace("Z","+00:00"))
    if cutoff.tzinfo is None or cutoff.utcoffset() is None:
        raise ValueError("cutoff_utc must be timezone-aware")

    records={str(r.get("source_key")):r for r in manifest.get("records",[])}
    match_index=manifest.get("match_index",[])
    by_league=defaultdict(lambda:{
        "matches_seen":0,"shots_endpoint_matches":0,"matches_with_shots":0,
        "matches_with_complete_xg":0,"shots_total":0,"shots_with_xg":0,
        "shots_missing_xg":0,"confirmed_lineup_matches":0,
        "predicted_lineup_matches":0,"stats_matches":0,"event_matches":0,
        "completed_matches_before_cutoff":0,"teams_with_five_complete_xg_matches":0,
        "_team_xg_match_counts":defaultdict(int)
    })
    errors_by_match=defaultdict(int)

    for error in manifest.get("errors",[]):
        key=str(error.get("source_key",""))
        parts=key.split("/")
        if len(parts)>=2 and parts[0]=="matches":
            errors_by_match[parts[1]]+=1

    for match in match_index:
        league=str(match.get("league") or "UNCLASSIFIED")
        mid=str(match.get("match_id") or "")
        summary=by_league[league]
        summary["matches_seen"]+=1
        prefix=f"matches/{mid}"
        shots_record=records.get(prefix+"/shots")
        shots_payload=read_payload(shots_record) if shots_record else None
        shots=extract_shots(shots_payload) if shots_payload else None
        xg_complete=False
        home_id=str(match.get("home_team_id") or "")
        away_id=str(match.get("away_team_id") or "")
        if shots_record and shots_record.get("http_status")==200 and shots is not None:
            summary["shots_endpoint_matches"]+=1
            if shots:
                summary["matches_with_shots"]+=1
            summary["shots_total"]+=len(shots)
            valid=0
            unknown_team=0
            home_xg=away_xg=0.0
            for shot in shots:
                if not isinstance(shot,dict):
                    summary["shots_missing_xg"]+=1
                    continue
                value=shot.get("expected_goals")
                team_id=str(shot.get("team_id") or "")
                if isinstance(value,(int,float)) and math.isfinite(float(value)) and 0<=float(value)<=1:
                    valid+=1
                    if team_id==home_id and home_id:
                        home_xg+=float(value)
                    elif team_id==away_id and away_id:
                        away_xg+=float(value)
                    else:
                        unknown_team+=1
                else:
                    summary["shots_missing_xg"]+=1
            summary["shots_with_xg"]+=valid
            complete=(bool(shots) and valid==len(shots) and unknown_team==0
                      and bool(home_id) and bool(away_id))
            if complete:
                summary["matches_with_complete_xg"]+=1
                xg_complete=True
        lineup_record=records.get(prefix+"/lineups")
        if lineup_record and lineup_record.get("http_status")==200:
            status=lineup_status(read_payload(lineup_record))
            if status=="CONFIRMED":
                summary["confirmed_lineup_matches"]+=1
            elif status=="PREDICTED":
                summary["predicted_lineup_matches"]+=1
        stats_record=records.get(prefix+"/stats")
        stats_data=payload_data(read_payload(stats_record)) if stats_record else None
        if stats_record and stats_record.get("http_status")==200 and stats_data is not None and (
            isinstance(stats_data.get("stats"),(list,dict)) or isinstance(stats_data.get("statistics"),(list,dict))
        ):
            summary["stats_matches"]+=1
        events_record=records.get(prefix+"/events")
        events_data=payload_data(read_payload(events_record)) if events_record else None
        if events_record and events_record.get("http_status")==200 and events_data is not None and (
            isinstance(events_data.get("events"),list) or isinstance(events_data.get("periods"),list)
        ):
            summary["event_matches"]+=1

        kickoff=match.get("kickoff_utc")
        try:
            kickoff_dt=datetime.fromisoformat(str(kickoff).replace("Z","+00:00")) if kickoff else None
        except ValueError:
            kickoff_dt=None
        completed=bool(match.get("completed"))
        if completed and kickoff_dt and kickoff_dt.tzinfo and kickoff_dt.astimezone(timezone.utc)<cutoff.astimezone(timezone.utc):
            summary["completed_matches_before_cutoff"]+=1
            if xg_complete:
                if home_id: summary["_team_xg_match_counts"][home_id]+=1
                if away_id: summary["_team_xg_match_counts"][away_id]+=1

    result={}
    for league,summary in by_league.items():
        teams=summary.pop("_team_xg_match_counts")
        summary["xg_complete_rate"]=round(summary["matches_with_complete_xg"]/summary["matches_seen"],4) if summary["matches_seen"] else None
        summary["shot_xg_field_coverage"]=round(summary["shots_with_xg"]/summary["shots_total"],4) if summary["shots_total"] else None
        summary["teams_with_five_complete_xg_matches"]=sum(count>=5 for count in teams.values())
        summary["teams_observed_in_complete_xg_history"]=len(teams)
        result[league]=summary

    return {
        "schema":"pitchapi-private-coverage-report-v1",
        "generated_at_utc":datetime.now(timezone.utc).isoformat(),
        "cutoff_utc":cutoff.astimezone(timezone.utc).isoformat(),
        "provider":"PitchAPI",
        "use_status":"RESEARCH_ONLY_NOT_A_LICENSED_BETTING_INTEGRATION_FEED",
        "raw_payloads_committed":False,
        "matches_seen":manifest.get("matches_seen",len(match_index)),
        "matches_skipped_unclassified_or_out_of_scope":manifest.get("matches_skipped_unclassified_or_out_of_scope",0),
        "data_shape_error_count":len(manifest.get("data_shape_errors",[])),
        "provider_error_count":len(manifest.get("errors",[])),
        "stopped_on_rate_limit":manifest.get("stopped_on_rate_limit",False),
        "match_index_available":bool(match_index),
        "by_league":result,
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",required=True)
    parser.add_argument("--cutoff-utc")
    parser.add_argument("--out",required=True)
    args=parser.parse_args()
    report=build_coverage_report(args.manifest,args.cutoff_utc)
    out=Path(args.out)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":
    main()
