#!/usr/bin/env python3
"""Create immutable pre-kickoff locks from reconciled ESPN/Open-Matchday fixtures."""
from __future__ import annotations
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from offline_model_engine import load_matches, predict, normalize_name
from forecast_locker import lock_forecast
from supplemental_results import load_supplemental_results

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def utc(value):
    return datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)

def create_locks(workbook, reconciliation_path, espn_path, open_manifest_path, now=None, lock_root=None):
    now=now or datetime.now(timezone.utc)
    workbook=Path(workbook)
    if not workbook.exists():
        return {"status":"SKIPPED","reason":"CANONICAL_WORKBOOK_NOT_PRESENT","created":0,"skipped":0}
    rec=read_json(reconciliation_path); espn=read_json(espn_path); op=read_json(open_manifest_path)
    # All three artifacts must describe the same recent source snapshots.
    for label,stamp in (("ESPN",espn.get("created_at_utc")),("OPEN_MATCHDAY",op.get("created_at_utc")),("RECONCILIATION",rec.get("created_at_utc"))):
        if not stamp:
            return {"status":"SKIPPED","reason":f"MISSING_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        age=(now-utc(stamp)).total_seconds()
        if age < -300:
            return {"status":"SKIPPED","reason":f"FUTURE_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        if age>12*3600:
            return {"status":"SKIPPED","reason":f"STALE_{label}_SNAPSHOT","created":0,"skipped":0}
    if rec.get("espn_retrieved_at_utc") != espn.get("created_at_utc") or rec.get("open_matchday_retrieved_at_utc") != op.get("created_at_utc"):
        return {"status":"SKIPPED","reason":"RECONCILIATION_SOURCE_SNAPSHOT_MISMATCH","created":0,"skipped":0}
    rows=load_matches(workbook)
    supplemental=load_supplemental_results(workbook,open_manifest_path,rows,now=now)
    if supplemental["status"]=="FAIL":
        return {"status":"SKIPPED","reason":supplemental["reason"],"created":0,"skipped":0,"supplemental_counts":supplemental.get("counts",{})}
    if supplemental["status"]=="OK": rows.extend(supplemental["records"])
    rows.sort(key=lambda r:(r["date"],r["league"],r["home"],r["away"]))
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
        def team_history(key):
            return [r for r in history if r["league"]==league and
                    (r.get("home_key",normalize_name(r["home"]))==key or
                     r.get("away_key",normalize_name(r["away"]))==key)]
        home_history=team_history(hk); away_history=team_history(ak)
        min_team_history=10
        def xg_window_complete(team_rows):
            window=team_rows[-5:]
            return len(window)==5 and all(
                (r.get("hxg") is not None and r.get("axg") is not None)
                for r in window)
        # A long gap between the last recorded match and kickoff means the team form is stale.
        max_history_age_days=14
        home_last=max((r["date"] for r in home_history),default=None)
        away_last=max((r["date"] for r in away_history),default=None)
        home_age=(kickoff.date()-home_last).days if home_last else None
        away_age=(kickoff.date()-away_last).days if away_last else None
        history_fresh=(home_age is not None and away_age is not None and
                        home_age<=max_history_age_days and away_age<=max_history_age_days)
        history_ready=(len(home_history)>=min_team_history and len(away_history)>=min_team_history and history_fresh)
        form=predict(history,league,hk,ak,"form") if history_ready else None
        xg=(predict(history,league,hk,ak,"xg")
            if history_ready and xg_window_complete(home_history) and xg_window_complete(away_history)
            else None)
        predictions={}
        if form: predictions["form"]=form
        if xg: predictions["xg"]=xg
        if form and xg:
            from offline_model_engine import summarize
            predictions["harman50"]=summarize((form["lambda_home"]+xg["lambda_home"])/2,
                                               (form["lambda_away"]+xg["lambda_away"])/2)
        if not predictions:
            reason=("STALE_TEAM_HISTORY" if len(home_history)>=min_team_history and len(away_history)>=min_team_history and not history_fresh else "INSUFFICIENT_VERIFIED_HISTORY")
            skipped.append({"event_id":str(event["event_id"]),"reason":reason,
                            "home_prior_matches":len(home_history),"away_prior_matches":len(away_history),
                            "home_history_age_days":home_age,"away_history_age_days":away_age})
            continue
        slug=event.get("league_slug","league").replace(".","-")
        fid=f"{slug}-{event['event_id']}"
        payload={
          "forecast_id":fid,"created_at_utc":now.isoformat(),"kickoff_utc":kickoff.isoformat(),
          "input_cutoff_utc":now.isoformat(),"league":league,"home":home,"away":away,
          "source_event_id":str(event["event_id"]),"model_version":"core-v1-historical-parity",
          "source_snapshot_ids":[f"open-matchday:{op.get('created_at_utc')}:{sha(open_manifest_path)}",
                                 f"espn:{espn.get('created_at_utc')}:{sha(espn_path)}",
                                 f"reconciliation:{rec.get('created_at_utc')}:{sha(reconciliation_path)}",
                                 f"canonical-workbook:{sha(workbook)}",
                                 f"supplemental-manifest:{supplemental.get('source_manifest_sha256','NOT_AVAILABLE')}"],
          "predictions":predictions,
          "data_quality":{
            "fixture_identity":"MATCHED_BY_EXPLICIT_ALIAS_AND_DATE_ACROSS_TWO_SOURCES",
            "minimum_prior_matches_per_team":min_team_history,
            "maximum_team_history_age_days":max_history_age_days,
            "home_prior_matches":len(home_history),
            "away_prior_matches":len(away_history),
            "home_last_prior_match_date":home_last.isoformat() if home_last else None,
            "away_last_prior_match_date":away_last.isoformat() if away_last else None,
            "home_history_age_days_at_kickoff":home_age,
            "away_history_age_days_at_kickoff":away_age,
            "last_five_xg_complete_both_teams":bool(xg),
            "historical_xg":"LAST_FIVE_COMPLETE_FOR_BOTH_TEAMS" if xg else "INSUFFICIENT_OR_MISSING",
            "confirmed_lineups":"NOT_AVAILABLE",
            "injuries_suspensions":"NOT_AVAILABLE",
            "bookmaker_odds":"NOT_AVAILABLE",
            "referee_cards":"NOT_AVAILABLE",
            "same_day_history":"EXCLUDED",
            "model_scope":"FORM_XG_HARMAN50_CORE_V1_ONLY",
            "supplemental_form_results":supplemental.get("counts",{}),
            "canonical_workbook_sha256":sha(workbook),
            "reconciliation_sha256":sha(reconciliation_path),
            "open_matchday_manifest_sha256":sha(open_manifest_path),
            "espn_manifest_sha256":sha(espn_path),
            "supplemental_xg_policy":"MISSING_XG_REMAINS_NULL_XG_ARM_BLOCKED_IF_LAST_FIVE_INCOMPLETE"
          }
        }
        try:
            lock_forecast(payload,now=now,root=lock_root or ROOT/"forecast_locks")
            created.append({"forecast_id":fid,"event_id":str(event["event_id"]),"models":list(predictions)})
        except FileExistsError:
            skipped.append({"event_id":str(event["event_id"]),"reason":"ALREADY_LOCKED"})
    return {"status":"OK","created":len(created),"skipped":len(skipped),"created_records":created,"skipped_records":skipped,"supplemental_results":supplemental.get("counts",{}),"supplemental_status":supplemental.get("status")}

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
