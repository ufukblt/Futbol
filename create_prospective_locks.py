#!/usr/bin/env python3
"""Legacy ESPN/Open-Matchday lock route; held until a rights-cleared source path is used."""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from offline_model_engine import load_matches, predict, normalize_name, team_history_freshness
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

def load_alias_map(workbook):
    from openpyxl import load_workbook
    wb=load_workbook(workbook,read_only=True,data_only=True)
    try:
        if "Takim_Adi_Denetimi" not in wb.sheetnames:
            raise ValueError("Takim_Adi_Denetimi alias sheet missing")
        ws=wb["Takim_Adi_Denetimi"]
        rows=ws.iter_rows(values_only=True)
        header=next(rows,None)
        if not header: raise ValueError("team alias sheet is empty")
        idx={str(v).strip():i for i,v in enumerate(header) if v is not None}
        required=("Lig","Kaynak takım adı","Standart eşleşme anahtarı")
        if any(k not in idx for k in required):
            raise ValueError("team alias sheet schema is incomplete")
        return {(str(row[idx["Lig"]]),str(row[idx["Kaynak takım adı"]])):str(row[idx["Standart eşleşme anahtarı"]])
                for row in rows if row and row[idx["Lig"]] is not None and row[idx["Kaynak takım adı"]] is not None and row[idx["Standart eşleşme anahtarı"]] is not None}
    finally:
        wb.close()

def merge_recent_open_matchday_results(rows, workbook, open_manifest_path, root=ROOT, as_of_utc=None):
    """Add only completed score rows from the timestamped Open-Matchday snapshot to Form history.
    xG fields remain null. Conflicting duplicate scores are excluded rather than guessed.
    """
    op=read_json(open_manifest_path)
    if as_of_utc is None:
        # A snapshot may contain results only up to its own capture time.
        # Never use wall-clock time here: that would admit rows published after
        # the immutable snapshot and silently leak future results into history.
        stamps=[]
        for rec in op.get("records",[]):
            stamp=str(rec.get("snapshot_dir") or "")
            try:
                stamps.append(datetime.strptime(stamp,"%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc))
            except ValueError:
                continue
        if not stamps:
            raise ValueError("snapshot timestamp missing; explicit as_of_utc is required")
        as_of_utc=max(stamps)
    if as_of_utc.tzinfo is None: raise ValueError("as_of_utc must be timezone-aware")
    aliases=None
    by_key={}
    for row in rows:
        key=(row["league"],row["date"],row.get("home_key",normalize_name(row["home"])),row.get("away_key",normalize_name(row["away"])))
        by_key[key]=dict(row)
    conflicts=[]; added=0; files_read=0
    for rec in op.get("records",[]):
        if rec.get("dataset")!="results" or rec.get("status")!="FETCHED":
            continue
        source_file=Path(root)/"data_snapshots"/rec.get("snapshot_dir","")/rec.get("file","")
        if not source_file.exists():
            continue
        if aliases is None:
            aliases=load_alias_map(workbook)
        files_read+=1
        with source_file.open(encoding="utf-8-sig",newline="") as f:
            for raw in csv.DictReader(f):
                try:
                    match_date=datetime.fromisoformat(str(raw.get("date",""))[:10]).date()
                    if match_date>as_of_utc.astimezone(timezone.utc).date(): continue
                    hg=float(raw.get("ft_home")); ag=float(raw.get("ft_away"))
                    if not hg.is_integer() or not ag.is_integer() or hg<0 or ag<0: continue
                    home=str(raw.get("home") or "").strip(); away=str(raw.get("away") or "").strip()
                    league=str(rec.get("league") or "")
                    if not home or not away or league not in {"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}: continue
                    hk=aliases.get((league,home)) if aliases is not None else None; ak=aliases.get((league,away)) if aliases is not None else None
                    if not hk or not ak:
                        continue
                    key=(league,match_date,hk,ak)
                    new={"league":league,"date":match_date,"home":home,"away":away,"home_key":hk,"away_key":ak,
                         "hg":int(hg),"ag":int(ag),"hxg":None,"axg":None,
                         "form_source":"open_matchday_results","form_snapshot_sha256":next((x.get("sha256") for x in op.get("records",[]) if x.get("dataset")=="results" and x.get("league")==league),None)}
                    old=by_key.get(key)
                    if old:
                        if int(old["hg"])!=int(hg) or int(old["ag"])!=int(ag):
                            conflicts.append({"league":league,"date":match_date.isoformat(),"home":home,"away":away})
                            by_key.pop(key,None)
                        continue
                    by_key[key]=new; added+=1
                except (TypeError,ValueError):
                    continue
    merged=sorted(by_key.values(),key=lambda x:(x["date"],x["league"],x["home"],x["away"]))
    return merged,{"result_files_read":files_read,"recent_completed_rows_added":added,"conflicting_duplicate_rows":conflicts}

def history_before_fixture(rows, kickoff):
    """Strictly exclude all same-calendar-day matches to avoid same-day result leakage."""
    return [r for r in rows if r["date"] < kickoff.date()]

def create_locks(workbook, reconciliation_path, espn_path, open_manifest_path, now=None, lock_root=None, max_history_age_days=14, root=ROOT):
    now=now or datetime.now(timezone.utc)
    workbook=Path(workbook)
    if not workbook.exists():
        return {"status":"SKIPPED","reason":"CANONICAL_WORKBOOK_NOT_PRESENT","created":0,"skipped":0}
    # This legacy route depends on Open-Matchday (non-commercial terms) and
    # ESPN public endpoints (commercial rights not established). Preserve all
    # existing locks, but never create new commercial locks from this route.
    return {
        "status":"HELD",
        "reason":"RIGHTS_HOLD_OPEN_MATCHDAY_NONCOMMERCIAL_AND_ESPN_RIGHTS_UNVERIFIED",
        "created":0,
        "skipped":0,
        "created_records":[],
        "skipped_records":[],
        "commercial_lock_creation_enabled":False,
        "historical_locks_preserved":True,
        "required_replacement":"StrikerAPI rights-cleared fixtures/results plus OpenFootball CC0 history",
    }
    rec=read_json(reconciliation_path); espn=read_json(espn_path); op=read_json(open_manifest_path)
    # Stale snapshots are not eligible for a prospective lock.
    for label,stamp in (("ESPN",espn.get("created_at_utc")),("OPEN_MATCHDAY",op.get("created_at_utc"))):
        if not stamp:
            return {"status":"SKIPPED","reason":f"MISSING_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        age_seconds=(now-utc(stamp)).total_seconds()
        if age_seconds<0:
            return {"status":"SKIPPED","reason":f"FUTURE_{label}_SNAPSHOT_TIMESTAMP","created":0,"skipped":0}
        if age_seconds>12*3600:
            return {"status":"SKIPPED","reason":f"STALE_{label}_SNAPSHOT","created":0,"skipped":0}
    rows=load_matches(workbook)
    rows,history_merge=merge_recent_open_matchday_results(rows,workbook,open_manifest_path,root=root,as_of_utc=now)
    alias=load_alias_map(workbook)
    for r in rows:
        alias.setdefault((r["league"],r["home"]),r.get("home_key",normalize_name(r["home"])))
        alias.setdefault((r["league"],r["away"]),r.get("away_key",normalize_name(r["away"])))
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
        history=history_before_fixture(rows,kickoff)
        # Freshness is measured at the information cutoff, not at the future kickoff.
        # Using kickoff.date() penalized fixtures for days that had not happened yet.
        freshness=team_history_freshness(history,league,hk,ak,now.astimezone(timezone.utc).date(),max_history_age_days)
        if not freshness["fresh"]:
            skipped.append({"event_id":str(event["event_id"]),"reason":"STALE_OR_MISSING_TEAM_HISTORY","history_freshness":freshness})
            continue
        form=predict(history,league,hk,ak,"form")
        # xG/Harman stay null here: this route has no source-cleared, point-in-time
        # xG snapshot for the fixture. Do not silently reuse the workbook's mixed-source xG.
        predictions={"form":form,"xg":None,"harman50":None}
        if form is None:
            skipped.append({"event_id":str(event["event_id"]),"reason":"INSUFFICIENT_VERIFIED_FORM_HISTORY","history_freshness":freshness})
            continue
        slug=event.get("league_slug","league").replace(".","-")
        fid=f"{slug}-{event['event_id']}"
        payload={
          "forecast_id":fid,"created_at_utc":now.isoformat(),"kickoff_utc":kickoff.isoformat(),
          "input_cutoff_utc":now.isoformat(),"league":league,"home":home,"away":away,
          "source_event_id":str(event["event_id"]),"model_version":"form-v1-last5-chronological-freshness-guard",
          "source_snapshot_ids":[f"canonical_workbook:{sha(workbook)}",
                                 f"open-matchday:{op.get('created_at_utc')}:{sha(open_manifest_path)}",
                                 f"espn:{espn.get('created_at_utc')}:{sha(espn_path)}",
                                 f"fixture_reconciliation:{sha(reconciliation_path)}"],
          "predictions":predictions,
          "data_quality":{
            "fixture_identity":"MATCHED_BY_EXPLICIT_ALIAS_AND_DATE_ACROSS_TWO_SOURCES",
            "historical_xg":"NOT_USED_SOURCE_AND_POINT_IN_TIME_CLEARANCE_REQUIRED",
            "form_history_source":"CANONICAL_WORKBOOK_PLUS_OPEN_MATCHDAY_COMPLETED_RESULTS",
            "form_history_merge":history_merge,
            "team_history_freshness":freshness,
            "form_history_max_age_days":max_history_age_days,
            "confirmed_lineups":"NOT_AVAILABLE",
            "injuries_suspensions":"NOT_AVAILABLE",
            "bookmaker_odds":"NOT_AVAILABLE",
            "referee_cards":"NOT_AVAILABLE",
            "same_day_history":"EXCLUDED",
            "model_scope":"FORM_ONLY_UNTIL_XG_SOURCE_IS_POINT_IN_TIME_AND_RIGHTS_CLEARED",
            "same_day_history_excluded":True
          }
        }
        try:
            lock_forecast(payload,now=now,root=lock_root or ROOT/"forecast_locks")
            created.append({"forecast_id":fid,"event_id":str(event["event_id"]),"models":[name for name,value in predictions.items() if value is not None]})
        except FileExistsError:
            skipped.append({"event_id":str(event["event_id"]),"reason":"ALREADY_LOCKED"})
    return {"status":"OK","created":len(created),"skipped":len(skipped),"created_records":created,"skipped_records":skipped,"history_merge":history_merge}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--reconciliation",default=str(ROOT/"reconciliation_reports"/"latest.json"))
    ap.add_argument("--espn",default=str(ROOT/"espn_snapshots"/"latest.json"))
    ap.add_argument("--open-manifest",default=str(ROOT/"data_snapshots"/"latest.json"))
    ap.add_argument("--max-history-age-days",type=int,default=14)
    args=ap.parse_args()
    result=create_locks(args.workbook,args.reconciliation,args.espn,args.open_manifest,max_history_age_days=args.max_history_age_days)
    out=ROOT/"forecast_locks"/"latest_run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
