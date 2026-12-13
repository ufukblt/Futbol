#!/usr/bin/env python3
"""Create immutable pre-kickoff locks from reconciled ESPN/Open-Matchday fixtures."""
from __future__ import annotations
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from offline_model_engine import load_matches, predict, normalize_name
from forecast_locker import lock_forecast

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def utc(value):
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def team_history_readiness(rows, league, home, away, kickoff, min_matches=10, max_age_days=14, xg_window=5):
    """Check strictly-prior league history, minimum sample, recency and xG completeness."""
    target_date=utc(kickoff).date() if isinstance(kickoff,str) else kickoff.astimezone(timezone.utc).date()
    eligible=[r for r in rows if r.get("league")==league and r["date"]<target_date]

    def side_rows(team):
        return [r for r in eligible
                if r.get("home_key",normalize_name(r["home"]))==team
                or r.get("away_key",normalize_name(r["away"]))==team]

    home_rows=side_rows(home)
    away_rows=side_rows(away)

    def latest_age(team_rows):
        last=max((r["date"] for r in team_rows),default=None)
        age=(target_date-last).days if last else None
        return last,age

    home_last,home_age=latest_age(home_rows)
    away_last,away_age=latest_age(away_rows)
    enough=len(home_rows)>=min_matches and len(away_rows)>=min_matches
    fresh=(home_age is not None and away_age is not None
           and home_age<=max_age_days and away_age<=max_age_days)
    def complete_xg(team_rows):
        window=team_rows[-xg_window:]
        return len(window)==xg_window and all(
            r.get("hxg") is not None and r.get("axg") is not None for r in window
        )
    return {
        "ready": enough and fresh,
        "enough_history": enough,
        "fresh_history": fresh,
        "home_prior_matches": len(home_rows),
        "away_prior_matches": len(away_rows),
        "home_last_prior_match_date": home_last.isoformat() if home_last else None,
        "away_last_prior_match_date": away_last.isoformat() if away_last else None,
        "home_history_age_days": home_age,
        "away_history_age_days": away_age,
        "home_xg_window_complete": complete_xg(home_rows),
        "away_xg_window_complete": complete_xg(away_rows),
        "xg_window_complete": complete_xg(home_rows) and complete_xg(away_rows),
        "minimum_prior_matches": min_matches,
        "maximum_history_age_days": max_age_days,
        "xg_window_matches": xg_window,
    }

def create_locks(workbook, reconciliation_path, espn_path, open_manifest_path, now=None, lock_root=None):
    now=now or datetime.now(timezone.utc)
    workbook=Path(workbook)
    if not workbook.exists():
        return {"status":"SKIPPED","reason":"CANONICAL_WORKBOOK_NOT_PRESENT","created":0,"skipped":0}
    rec=read_json(reconciliation_path); espn=read_json(espn_path); op=read_json(open_manifest_path)
    # All three artifacts must be timestamped, fresh and refer to the same source snapshots.
    for label,stamp in (("ESPN",espn.get("created_at_utc")),
                        ("OPEN_MATCHDAY",op.get("created_at_utc")),
                        ("RECONCILIATION",rec.get("created_at_utc"))):
        if not stamp:
            return {"status":"SKIPPED","reason":f"MISSING_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        age=(now-utc(stamp)).total_seconds()
        if age < -300:
            return {"status":"SKIPPED","reason":f"FUTURE_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        if age > 12*3600:
            return {"status":"SKIPPED","reason":f"STALE_{label}_SNAPSHOT","created":0,"skipped":0}
    if (rec.get("espn_retrieved_at_utc") != espn.get("created_at_utc")
            or rec.get("open_matchday_retrieved_at_utc") != op.get("created_at_utc")):
        return {"status":"SKIPPED","reason":"RECONCILIATION_SOURCE_SNAPSHOT_MISMATCH","created":0,"skipped":0}
    rows=load_matches(workbook)
    alias={}
    for r in rows:
        alias[(r["league"],r["home"])]=r.get("home_key",normalize_name(r["home"]))
        alias[(r["league"],r["away"])]=r.get("away_key",normalize_name(r["away"]))
    events={str(e.get("event_id")):e for e in espn.get("events",[]) if e.get("event_id")}
    created=[]; skipped=[]
    for fixture in rec.get("records",[]):
        if fixture.get("status")!="MATCHED" or not fixture.get("espn_event_id"): continue
        event=events.get(str(fixture["espn_event_id"]))
        if not event or event.get("completed") is True or event.get("status_state")!="pre": continue
        kickoff_value=event.get("kickoff_utc")
        if not kickoff_value: continue
        kickoff=utc(kickoff_value)
        if kickoff<=now: continue
        league=fixture["league"]; home=fixture["open_home"]; away=fixture["open_away"]
        hk=alias.get((league,home),normalize_name(home)); ak=alias.get((league,away),normalize_name(away))
        history=[r for r in rows if r["date"]<kickoff.date()]
        readiness=team_history_readiness(rows,league,hk,ak,kickoff)
        form=predict(history,league,hk,ak,"form") if readiness["ready"] else None
        xg=(predict(history,league,hk,ak,"xg")
            if readiness["ready"] and readiness["xg_window_complete"] else None)
        # Preserve separate model tracks; unavailable tracks remain null.
        predictions={"form":form,"xg":xg,"harman50":None}
        if form and xg:
            from offline_model_engine import summarize
            predictions["harman50"]=summarize((form["lambda_home"]+xg["lambda_home"])/2,
                                               (form["lambda_away"]+xg["lambda_away"])/2)
        if not any(predictions.values()):
            if not readiness["fresh_history"] and readiness["enough_history"]:
                reason="STALE_TEAM_HISTORY"
            elif not readiness["enough_history"]:
                reason="INSUFFICIENT_VERIFIED_HISTORY"
            else:
                reason="XG_HISTORY_INCOMPLETE"
            skipped.append({"event_id":str(event["event_id"]),"reason":reason,**readiness})
            continue
        slug=event.get("league_slug","league").replace(".","-")
        fid=f"{slug}-{event['event_id']}"
        payload={
          "forecast_id":fid,"created_at_utc":now.isoformat(),"kickoff_utc":kickoff.isoformat(),
          "input_cutoff_utc":now.isoformat(),"league":league,"home":home,"away":away,
          "source_event_id":str(event["event_id"]),"model_version":"repository-core-v1-research-only",
          "model_code_sha256":sha(ROOT/"offline_model_engine.py"),
          "lock_pipeline_code_sha256":sha(Path(__file__)),
          "source_snapshot_ids":[f"open-matchday:{op.get('created_at_utc')}:{sha(open_manifest_path)}",
                                 f"espn:{espn.get('created_at_utc')}:{sha(espn_path)}",
                                 f"reconciliation:{rec.get('created_at_utc')}:{sha(reconciliation_path)}",
                                 f"canonical-workbook:{sha(workbook)}"],
          "predictions":predictions,
          "data_quality":{
            "fixture_identity":"MATCHED_BY_EXPLICIT_ALIAS_AND_DATE_ACROSS_TWO_SOURCES",
            "minimum_prior_matches_per_team":readiness["minimum_prior_matches"],
            "maximum_team_history_age_days":readiness["maximum_history_age_days"],
            "home_prior_matches":readiness["home_prior_matches"],
            "away_prior_matches":readiness["away_prior_matches"],
            "home_last_prior_match_date":readiness["home_last_prior_match_date"],
            "away_last_prior_match_date":readiness["away_last_prior_match_date"],
            "home_history_age_days_at_kickoff":readiness["home_history_age_days"],
            "away_history_age_days_at_kickoff":readiness["away_history_age_days"],
            "last_five_xg_complete_both_teams":readiness["xg_window_complete"],
            "historical_xg":"LAST_FIVE_COMPLETE_FOR_BOTH_TEAMS" if xg else "INSUFFICIENT_OR_MISSING",
            "confirmed_lineups":"NOT_AVAILABLE",
            "injuries_suspensions":"NOT_AVAILABLE",
            "bookmaker_odds":"NOT_AVAILABLE",
            "referee_cards":"NOT_AVAILABLE",
            "same_day_history":"EXCLUDED",
            "model_scope":"FORM_XG_HARMAN50_CORE_V1_ONLY",
            "model_parity_to_v26_workbook":"NOT_VERIFIED",
            "production_release_status":"HOLD_RESEARCH_ONLY"
          }
        }
        try:
            lock_forecast(payload,now=now,root=lock_root or ROOT/"forecast_locks")
            created.append({"forecast_id":fid,"event_id":str(event["event_id"]),"models":[name for name,value in predictions.items() if value is not None]})
        except FileExistsError:
            skipped.append({"event_id":str(event["event_id"]),"reason":"ALREADY_LOCKED"})
    return {"status":"OK","created":len(created),"skipped":len(skipped),"created_records":created,"skipped_records":skipped}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--reconciliation",default=str(ROOT/"reconciliation_reports"/"latest.json"))
    ap.add_argument("--espn",default=str(ROOT/"espn_snapshots"/"latest.json"))
    ap.add_argument("--open-manifest",default=str(ROOT/"data_snapshots"/"latest.json"))
    args=ap.parse_args()
    result=create_locks(args.workbook,args.reconciliation,args.espn,args.open_manifest)
    out=ROOT/"forecast_locks"/"latest_run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
