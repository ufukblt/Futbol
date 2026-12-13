#!/usr/bin/env python3
"""Lock future-only XGMind draft forecasts after exact reconciliation to ESPN fixtures."""
from __future__ import annotations
import argparse, hashlib, json, math
from datetime import datetime, timezone
from pathlib import Path
from openpyxl import load_workbook
from forecast_locker import lock_forecast, utc
from offline_model_engine import normalize_name

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"V64_XGMIND_DRAFT_FORECASTS_2026-12-13.xlsx"
DEFAULT_RECON=ROOT/"reconciliation_reports"/"latest.json"

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def parse_num(value):
    number=float(value)
    if not math.isfinite(number): raise ValueError("non-finite numeric value")
    return number

def read_rows(workbook_path):
    wb=load_workbook(workbook_path,read_only=True,data_only=True)
    try:
        if "Bootstrap_137" not in wb.sheetnames:
            raise ValueError("Bootstrap_137 sheet missing")
        ws=wb["Bootstrap_137"]
        values=ws.iter_rows(values_only=True)
        header=None
        for row in values:
            if row and "fixture_id" in row:
                header=[str(x).strip() if x is not None else "" for x in row]
                break
        if header is None: raise ValueError("fixture_id header not found")
        idx={name:i for i,name in enumerate(header)}
        required=("fixture_id","league","home_team","away_team","kickoff_utc",
                  "lambda_home","lambda_away","p_home","p_draw","p_away",
                  "score","score_probability","top3","input_cutoff_utc",
                  "xg_snapshot_retrieved_utc","xg_source_sha256","xg_license",
                  "home_xg_age_days","away_xg_age_days","forecast_status")
        missing=[name for name in required if name not in idx]
        if missing: raise ValueError("missing columns: "+",".join(missing))
        rows=[]
        for row in values:
            if not row or row[idx["fixture_id"]] is None: continue
            rows.append({name:row[idx[name]] for name in required})
        return rows
    finally:
        wb.close()

def freshness_label(home_age,away_age):
    return "FRESH_LE_14D" if max(home_age,away_age)<=14 else "STALE_GT_14D"

def create_xgmind_locks(workbook_path=DEFAULT_WORKBOOK,reconciliation_path=DEFAULT_RECON,
                        now=None,lock_root=None,min_minutes_to_kickoff=10):
    now=now or datetime.now(timezone.utc)
    workbook_path=Path(workbook_path); reconciliation_path=Path(reconciliation_path)
    if not workbook_path.exists():
        return {"status":"SKIPPED","reason":"XGMIND_WORKBOOK_NOT_PRESENT","created":0,"skipped":0}
    if not reconciliation_path.exists():
        return {"status":"SKIPPED","reason":"RECONCILIATION_NOT_PRESENT","created":0,"skipped":0}
    rec=json.loads(reconciliation_path.read_text(encoding="utf-8"))
    for label,key in (("ESPN","espn_retrieved_at_utc"),("OPEN_MATCHDAY","open_matchday_retrieved_at_utc")):
        stamp=rec.get(key)
        if not stamp or (now-utc(stamp)).total_seconds()<0 or (now-utc(stamp)).total_seconds()>12*3600:
            return {"status":"SKIPPED","reason":f"STALE_{label}_RECONCILIATION","created":0,"skipped":0}
    records=rec.get("records",[])
    workbook_hash=digest(workbook_path)
    rows=read_rows(workbook_path)
    created=[]; skipped=[]
    seen=set()
    for row in rows:
        fid=str(row["fixture_id"])
        try:
            if str(row["forecast_status"])!="DRAFT_XG_ONLY_NOT_LOCKED":
                raise ValueError("NOT_AN_UNLOCKED_XGMIND_DRAFT")
            league=str(row["league"]); home=str(row["home_team"]); away=str(row["away_team"])
            kickoff=utc(str(row["kickoff_utc"]))
            if kickoff <= now:
                raise ValueError("KICKOFF_ALREADY_PASSED")
            if (kickoff-now).total_seconds() < min_minutes_to_kickoff*60:
                raise ValueError("INSUFFICIENT_PREMATCH_LOCK_BUFFER")
            cutoff=utc(str(row["input_cutoff_utc"]))
            snapshot=utc(str(row["xg_snapshot_retrieved_utc"]))
            if cutoff>now or snapshot>cutoff:
                raise ValueError("SOURCE_TIMESTAMP_AFTER_CUTOFF")
            candidates=[]
            for item in records:
                if item.get("status")!="MATCHED" or item.get("league")!=league:
                    continue
                if normalize_name(item.get("open_home",""))!=normalize_name(home):
                    continue
                if normalize_name(item.get("open_away",""))!=normalize_name(away):
                    continue
                if not item.get("espn_event_id") or not item.get("espn_kickoff_utc"):
                    continue
                if utc(item["espn_kickoff_utc"])==kickoff:
                    candidates.append(item)
            if len(candidates)!=1:
                raise ValueError("FIXTURE_RECONCILIATION_NOT_UNIQUE")
            match=candidates[0]
            if str(match["espn_event_id"]) in seen:
                raise ValueError("DUPLICATE_ESPN_EVENT_ID")
            seen.add(str(match["espn_event_id"]))
            xg_sha=str(row["xg_source_sha256"]).lower()
            if len(xg_sha)!=64 or any(c not in "0123456789abcdef" for c in xg_sha):
                raise ValueError("INVALID_XGMIND_SOURCE_SHA256")
            ha=parse_num(row["home_xg_age_days"]); aa=parse_num(row["away_xg_age_days"])
            if ha<0 or aa<0: raise ValueError("INVALID_XG_AGE")
            if max(ha,aa)>14:
                raise ValueError("STALE_XG_INPUT_GT_14D")
            top3=json.loads(str(row["top3"]))
            if not isinstance(top3,list) or len(top3)<3: raise ValueError("INVALID_TOP3_JSON")
            xg={
                "lambda_home":parse_num(row["lambda_home"]),
                "lambda_away":parse_num(row["lambda_away"]),
                "p_home":parse_num(row["p_home"]),
                "p_draw":parse_num(row["p_draw"]),
                "p_away":parse_num(row["p_away"]),
                "score":str(row["score"]),
                "score_probability":parse_num(row["score_probability"]),
                "top3":top3
            }
            # Use the actual lock execution time; never backdate to source cutoff.
            lock_created=now.astimezone(timezone.utc)
            lock_id="xgmind-"+str(match["espn_event_id"])
            payload={
                "forecast_id":lock_id,"created_at_utc":lock_created.isoformat(),
                "kickoff_utc":kickoff.isoformat(),"input_cutoff_utc":cutoff.isoformat(),
                "league":league,"home":home,"away":away,
                "source_event_id":str(match["espn_event_id"]),
                "model_version":"xgmind-v64-bootstrap-2026-12-13",
                "source_snapshot_ids":[
                    f"xgmind:{xg_sha}:{snapshot.isoformat()}",
                    f"v64_workbook:{workbook_hash}",
                    f"fixture_reconciliation:{digest(reconciliation_path)}"
                ],
                "predictions":{"form":None,"xg":xg,"harman50":None},
                "data_quality":{
                    "fixture_identity":"EXACT_LEAGUE_TEAM_KICKOFF_MATCH_TO_TWO_SOURCE_RECONCILIATION",
                    "xg_provider":"XGMIND_PUBLIC_ARCHIVE",
                    "xg_license":str(row["xg_license"]),
                    "xg_source_sha256":xg_sha,
                    "xg_snapshot_retrieved_at_utc":snapshot.isoformat(),
                    "home_xg_age_days":ha,"away_xg_age_days":aa,
                    "xg_age_max_days":max(ha,aa),
                    "xg_freshness_status":freshness_label(ha,aa),
                    "source_warning":"Historical xG age is retained as a separate diagnostic cohort; stale inputs are not production-cleared."
                }
            }
            lock_forecast(payload,now=now,root=lock_root or ROOT/"forecast_locks")
            created.append({"forecast_id":lock_id,"fixture_id":fid,"kickoff_utc":kickoff.isoformat(),
                            "xg_freshness_status":payload["data_quality"]["xg_freshness_status"]})
        except FileExistsError:
            skipped.append({"fixture_id":fid,"reason":"ALREADY_LOCKED"})
        except Exception as exc:
            skipped.append({"fixture_id":fid,"reason":str(exc)})
    return {"status":"OK","created":len(created),"skipped":len(skipped),
            "created_records":created,"skipped_records":skipped,
            "workbook_sha256":workbook_hash}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--reconciliation",default=str(DEFAULT_RECON))
    ap.add_argument("--min-minutes-to-kickoff",type=int,default=10)
    args=ap.parse_args()
    result=create_xgmind_locks(args.workbook,args.reconciliation,
        min_minutes_to_kickoff=args.min_minutes_to_kickoff)
    out=ROOT/"forecast_locks"/"xgmind_import_latest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
