#!/usr/bin/env python3
"""Create research-only immutable XGMind xG locks before kickoff.

Only forecast rows created by the current scorer, with exact ESPN reconciliation,
fresh source manifests, source hashes and a future kickoff are eligible. This does
not promote the model or write to Form/Harman50.
"""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from forecast_locker import lock_forecast, utc

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def sha_ok(value):
    value=str(value or "").lower()
    return len(value)==64 and all(c in "0123456789abcdef" for c in value)

def lock_xgmind_forecasts(forecasts_path, forecast_manifest_path, reconciliation_path,
                          espn_path, lock_root="forecast_locks", now=None, max_age_hours=12):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now=now.astimezone(timezone.utc)
    manifest=read_json(forecast_manifest_path)
    if manifest.get("schema")!="xgmind-xg-only-forecast-report-v1":
        raise ValueError("unsupported XGMind forecast manifest")
    if manifest.get("forecast_status")!="DRAFT_XG_ONLY_NOT_LOCKED" or manifest.get("model_ingestion_enabled") is not False:
        raise ValueError("only isolated XGMind draft outputs may enter the research locker")
    rows=read_csv(forecasts_path)
    if len(rows)!=int(manifest.get("forecast_count",-1)):
        raise ValueError("forecast row count does not match manifest")
    reconciliation=read_json(reconciliation_path)
    espn=read_json(espn_path)
    for label, snapshot in (("ESPN",espn),("RECONCILIATION",reconciliation)):
        stamp=snapshot.get("created_at_utc")
        if not stamp:
            raise ValueError(f"missing_{label}_snapshot_timestamp")
        age=(now-utc(stamp)).total_seconds()/3600
        if age < -5/60 or age > max_age_hours:
            raise ValueError(f"stale_or_future_{label}_snapshot")
    if reconciliation.get("schema")!="fixture-reconciliation-v2":
        raise ValueError("fresh fixture-reconciliation-v2 required")
    if reconciliation.get("espn_snapshot_status")!="FRESH" or reconciliation.get("open_matchday_snapshot_status")!="FRESH":
        raise ValueError("fixture source snapshots are not marked FRESH")
    events={str(e.get("event_id")):e for e in espn.get("events",[]) if e.get("event_id")}
    rec_by_event={str(r.get("espn_event_id")):r for r in reconciliation.get("records",[])
                  if r.get("status")=="MATCHED" and r.get("espn_event_id")}
    created=[]; skipped=[]; seen=set()
    root=Path(lock_root)
    for row in rows:
        fixture_id=str(row.get("fixture_id") or "")
        reason=None
        if not fixture_id:
            reason="MISSING_FIXTURE_ID"
        elif fixture_id in seen:
            reason="DUPLICATE_FIXTURE_ID"
        else:
            seen.add(fixture_id)
        if reason:
            skipped.append({"fixture_id":fixture_id,"reason":reason}); continue
        if row.get("forecast_status")!="DRAFT_XG_ONLY_NOT_LOCKED":
            skipped.append({"fixture_id":fixture_id,"reason":"UNEXPECTED_FORECAST_STATUS"}); continue
        if row.get("license")!="CC BY 4.0":
            skipped.append({"fixture_id":fixture_id,"reason":"XG_LICENSE_NOT_APPROVED"}); continue
        event_id=str(row.get("source_event_id") or "")
        if not event_id:
            skipped.append({"fixture_id":fixture_id,"reason":"NO_EXACT_ESPN_EVENT_ID"}); continue
        event=events.get(event_id); rec=rec_by_event.get(event_id)
        if not event or not rec:
            skipped.append({"fixture_id":fixture_id,"reason":"ESPN_EVENT_NOT_RECONCILED"}); continue
        if (str(rec.get("league"))!=str(row.get("league"))
                or str(rec.get("open_home"))!=str(row.get("home_team"))
                or str(rec.get("open_away"))!=str(row.get("away_team"))):
            skipped.append({"fixture_id":fixture_id,"reason":"EXACT_FIXTURE_IDENTITY_MISMATCH"}); continue
        if event.get("completed") is True or event.get("status_state")!="pre":
            skipped.append({"fixture_id":fixture_id,"reason":"ESPN_EVENT_NOT_PREMATCH"}); continue
        try:
            kickoff=utc(row["kickoff_utc"]); espn_kickoff=utc(event["kickoff_utc"])
            created_at=utc(row["forecast_created_at_utc"]); cutoff=utc(row["input_cutoff_utc"])
            xg_snapshot=utc(row.get("source_snapshot_retrieved_utc") or row.get("team_snapshot_retrieved_utc") or row.get("xg_snapshot_retrieved_utc"))
            fixture_snapshot=utc(row["fixture_source_retrieved_at_utc"])
        except Exception:
            skipped.append({"fixture_id":fixture_id,"reason":"INVALID_OR_MISSING_TIMESTAMP"}); continue
        if kickoff<=now or cutoff>=kickoff or created_at<cutoff or created_at>now:
            skipped.append({"fixture_id":fixture_id,"reason":"INVALID_PREKICKOFF_CHRONOLOGY"}); continue
        if (now-created_at).total_seconds()>max_age_hours*3600:
            skipped.append({"fixture_id":fixture_id,"reason":"STALE_FORECAST_GENERATION"}); continue
        if xg_snapshot>cutoff or fixture_snapshot>cutoff or xg_snapshot>=kickoff:
            skipped.append({"fixture_id":fixture_id,"reason":"SOURCE_SNAPSHOT_AFTER_INPUT_CUTOFF"}); continue
        if abs((kickoff-espn_kickoff).total_seconds())>15*60:
            skipped.append({"fixture_id":fixture_id,"reason":"ESPN_KICKOFF_CONFLICT"}); continue
        xg_sha=str(row.get("source_sha256") or row.get("team_source_sha256") or row.get("xg_source_sha256") or "")
        baseline_sha=str(row.get("baseline_source_sha256") or xg_sha)
        fixture_sha=str(row.get("fixture_source_sha256") or "")
        if not all(sha_ok(x) for x in (xg_sha,baseline_sha,fixture_sha)):
            skipped.append({"fixture_id":fixture_id,"reason":"INVALID_SOURCE_SHA256"}); continue
        try:
            home_age=int(row["home_xg_age_days"]); away_age=int(row["away_xg_age_days"])
            home_n=int(row["home_prior_valid_matches"]); away_n=int(row["away_prior_valid_matches"])
            if min(home_age,away_age)<0 or max(home_age,away_age)>45 or min(home_n,away_n)<5:
                raise ValueError()
            from datetime import date
            home_last=date.fromisoformat(row["home_latest_xg_match_date"])
            away_last=date.fromisoformat(row["away_latest_xg_match_date"])
            if home_last>=kickoff.date() or away_last>=kickoff.date():
                raise ValueError()
            if (kickoff.date()-home_last).days!=home_age or (kickoff.date()-away_last).days!=away_age:
                raise ValueError()
            top3=json.loads(row["top3"])
            prediction={
                "lambda_home":float(row["lambda_home"]),"lambda_away":float(row["lambda_away"]),
                "p_home":float(row["p_home"]),"p_draw":float(row["p_draw"]),"p_away":float(row["p_away"]),
                "score":row["score"],"score_probability":float(row["score_probability"]),"top3":top3
            }
            if any(not __import__("math").isfinite(prediction[k]) for k in ("lambda_home","lambda_away","p_home","p_draw","p_away","score_probability")):
                raise ValueError()
            if prediction["lambda_home"]<=0 or prediction["lambda_away"]<=0 or abs(sum(prediction[k] for k in ("p_home","p_draw","p_away"))-1)>0.002:
                raise ValueError()
        except Exception:
            skipped.append({"fixture_id":fixture_id,"reason":"INVALID_XG_FEATURES_OR_HISTORY"}); continue
        safe_id="xgmind-"+hashlib.sha256(fixture_id.encode("utf-8")).hexdigest()[:32]
        source_ids=[
            f"xgmind:{xg_sha}:{xg_snapshot.isoformat()}",
            f"xgmind-baseline:{baseline_sha}",
            f"open-matchday-fixture:{fixture_sha}:{fixture_snapshot.isoformat()}",
            f"espn-event:{event_id}"
        ]
        payload={
            "forecast_id":safe_id,"fixture_id":fixture_id,"source_event_id":event_id,
            "created_at_utc":created_at.isoformat(),"input_cutoff_utc":cutoff.isoformat(),
            "kickoff_utc":kickoff.isoformat(),"league":row["league"],
            "home":row.get("home_team",""),"away":row.get("away_team",""),
            "home_team_id":row.get("home_team_id",""),"away_team_id":row.get("away_team_id",""),
            "model_version":"xgmind-xg-only-last10-v1",
            "source_snapshot_ids":source_ids,
            "predictions":{"form":None,"xg":prediction,"harman50":None},
            "data_quality":{
                "model_scope":"XG_ONLY_RESEARCH",
                "xg_source":row.get("xg_source",""),
                "xg_license":"CC BY 4.0",
                "home_xg_age_days":home_age,"away_xg_age_days":away_age,
                "home_prior_valid_matches":home_n,"away_prior_valid_matches":away_n,
                "lineups":"NOT_AVAILABLE","injuries_suspensions":"NOT_AVAILABLE",
                "odds":"NOT_AVAILABLE","model_ingestion_enabled":False
            }
        }
        try:
            lock_forecast(payload,now=now,root=root)
            created.append({"forecast_id":safe_id,"fixture_id":fixture_id,"source_event_id":event_id})
        except FileExistsError:
            skipped.append({"fixture_id":fixture_id,"reason":"ALREADY_LOCKED"})
        except Exception as exc:
            skipped.append({"fixture_id":fixture_id,"reason":f"LOCK_REJECTED:{type(exc).__name__}:{exc}"})
    return {"status":"OK","created":len(created),"skipped":len(skipped),
            "created_records":created,"skipped_records":skipped}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--forecasts",required=True); p.add_argument("--forecast-manifest",required=True)
    p.add_argument("--reconciliation",required=True); p.add_argument("--espn",required=True)
    p.add_argument("--lock-root",default="forecast_locks"); p.add_argument("--max-age-hours",type=int,default=12)
    a=p.parse_args()
    result=lock_xgmind_forecasts(a.forecasts,a.forecast_manifest,a.reconciliation,a.espn,a.lock_root,max_age_hours=a.max_age_hours)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
