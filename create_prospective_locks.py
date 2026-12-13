#!/usr/bin/env python3
"""Create immutable pre-kickoff locks from reconciled fixtures and verified normalized history."""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

from offline_model_engine import predict, normalize_name, summarize
from forecast_locker import lock_forecast
from team_match_history import (
    build_normalized_result_rows,
    assess_league_result_freshness,
)

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
DEFAULT_FIXTURES=ROOT/"normalized_data"/"normalized_fixtures.csv"
DEFAULT_OBSERVATIONS=ROOT/"normalized_data"/"normalized_observations.csv"
DEFAULT_ALIASES=ROOT/"team_alias_registry_v64.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(value):
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def team_history_readiness(rows, league, home, away, kickoff, min_matches=10, max_age_days=14, xg_window=5):
    """Check strictly-prior same-league history, minimum sample, recency and xG completeness."""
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


def combine_harman50(form_prediction, xg_prediction):
    """Harman50 is the arithmetic mean of independent Form and xG lambdas."""
    if form_prediction is None or xg_prediction is None:
        return None
    home=(float(form_prediction["lambda_home"])+float(xg_prediction["lambda_home"]))/2
    away=(float(form_prediction["lambda_away"])+float(xg_prediction["lambda_away"]))/2
    return summarize(home,away)


def create_locks(workbook, reconciliation_path, espn_path, open_manifest_path,
                 normalized_fixtures_path=None, normalized_observations_path=None,
                 alias_registry_path=DEFAULT_ALIASES, now=None, lock_root=None,
                 max_result_age_hours=72, overdue_grace_hours=6):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now=now.astimezone(timezone.utc)
    workbook=Path(workbook)
    if not workbook.exists():
        return {"status":"SKIPPED","reason":"CANONICAL_WORKBOOK_NOT_PRESENT","created":0,"skipped":0}
    required_paths=(reconciliation_path,espn_path,open_manifest_path,
                    normalized_fixtures_path,normalized_observations_path,alias_registry_path)
    if any(path is None or not Path(path).is_file() for path in required_paths):
        return {"status":"SKIPPED","reason":"NORMALIZED_HISTORY_OR_SOURCE_ARTIFACT_NOT_PRESENT","created":0,"skipped":0}

    rec=read_json(reconciliation_path)
    espn=read_json(espn_path)
    op=read_json(open_manifest_path)

    # A fresh download can still contain stale upstream content. Require the
    # upstream build timestamp and hash carried by the Open-Matchday collector.
    upstream=op.get("upstream_build_summary") or {}
    upstream_stamp=upstream.get("generated_at_utc")
    upstream_sha=str(upstream.get("sha256","")).lower()
    if not upstream_stamp or len(upstream_sha)!=64 or any(c not in "0123456789abcdef" for c in upstream_sha):
        return {"status":"SKIPPED","reason":"MISSING_OR_INVALID_UPSTREAM_BUILD_PROVENANCE","created":0,"skipped":0}
    upstream_age=(now-utc(upstream_stamp)).total_seconds()/3600
    if upstream_age < -5/60 or upstream_age > 72 or upstream.get("freshness_status")!="FRESH":
        return {"status":"SKIPPED","reason":"STALE_OR_FUTURE_UPSTREAM_BUILD","created":0,"skipped":0}
    if any(str(r.get("upstream_build_summary_sha256","")).lower()!=upstream_sha
           for r in op.get("records",[]) if r.get("dataset") in {"fixtures","results"}):
        return {"status":"SKIPPED","reason":"UPSTREAM_BUILD_SUMMARY_HASH_MISMATCH","created":0,"skipped":0}

    # Source manifests must be timestamped, fresh and refer to the exact same captures.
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

    fixtures=read_csv(normalized_fixtures_path)
    observations=read_csv(normalized_observations_path)
    alias_registry=read_json(alias_registry_path)

    # The normalized CSVs must be traceable to the exact latest Open-Matchday manifest.
    manifest_records=op.get("records",[])
    fixture_records={str(r.get("sha256","")).lower():r for r in manifest_records
                     if r.get("dataset")=="fixtures" and r.get("sha256")}
    result_records={str(r.get("sha256","")).lower():r for r in manifest_records
                    if r.get("dataset")=="results" and r.get("sha256")}
    if not fixture_records or not result_records:
        return {"status":"SKIPPED","reason":"OPEN_MATCHDAY_MANIFEST_MISSING_FIXTURE_OR_RESULT_HASHES","created":0,"skipped":0}
    bad_fixture_hashes=[]
    for row in fixtures:
        if row.get("primary_source")!="open-matchday":
            continue
        digest=str(row.get("primary_snapshot_sha256","")).lower()
        manifest_record=fixture_records.get(digest)
        if not manifest_record:
            bad_fixture_hashes.append(row.get("primary_snapshot_sha256"));continue
        if row.get("primary_retrieved_at_utc") and utc(row["primary_retrieved_at_utc"]) != utc(manifest_record["retrieved_at_utc"]):
            bad_fixture_hashes.append(row.get("primary_snapshot_sha256"))
    if bad_fixture_hashes:
        return {"status":"SKIPPED","reason":"NORMALIZED_FIXTURE_SOURCE_HASH_OR_CAPTURE_MISMATCH","created":0,"skipped":0}
    bad_result_hashes=[]
    for row in observations:
        if row.get("source")!="open-matchday" or row.get("evidence_status")!="COMPLETED_MATCH_STAT":
            continue
        digest=str(row.get("snapshot_sha256","")).lower()
        manifest_record=result_records.get(digest)
        if not manifest_record:
            bad_result_hashes.append(row.get("snapshot_sha256"));continue
        if utc(row["observed_at_utc"]) != utc(manifest_record["retrieved_at_utc"]):
            bad_result_hashes.append(row.get("snapshot_sha256"))
    if bad_result_hashes:
        return {"status":"SKIPPED","reason":"NORMALIZED_RESULT_SOURCE_HASH_OR_CAPTURE_MISMATCH","created":0,"skipped":0}

    history,unresolved_aliases=build_normalized_result_rows(
        fixtures,observations,alias_registry,now.isoformat()
    )
    league_freshness=assess_league_result_freshness(
        fixtures,history,now.isoformat(),
        max_latest_result_age_hours=max_result_age_hours,
        overdue_grace_hours=overdue_grace_hours,
        unresolved_lookback_hours=72,
    )
    # Cross-check each normalized latest-result date against the upstream build summary.
    for league,status in league_freshness.items():
        result_record=next((r for r in manifest_records
                            if r.get("dataset")=="results" and r.get("league")==league),None)
        expected_latest=result_record.get("upstream_latest_result_date") if result_record else None
        if not result_record or expected_latest != status.get("latest_result_date"):
            status["eligible"]=False
            status["status"]="INELIGIBLE"
            status.setdefault("reasons",[]).append("UPSTREAM_LATEST_RESULT_DATE_MISMATCH")
    aliases=alias_registry.get("aliases",{})
    events={str(e.get("event_id")):e for e in espn.get("events",[]) if e.get("event_id")}
    created=[]
    skipped=[]

    for fixture in rec.get("records",[]):
        if fixture.get("status")!="MATCHED" or not fixture.get("espn_event_id"):
            continue
        event=events.get(str(fixture["espn_event_id"]))
        if not event or event.get("completed") is True or event.get("status_state")!="pre":
            continue
        kickoff_value=event.get("kickoff_utc")
        if not kickoff_value:
            continue
        kickoff=utc(kickoff_value)
        if kickoff<=now:
            continue

        league=fixture["league"]
        league_status=league_freshness.get(league)
        if not league_status or not league_status.get("eligible"):
            skipped.append({
                "event_id":str(event["event_id"]),
                "reason":"LEAGUE_RESULT_SOURCE_INELIGIBLE",
                "league_result_freshness":league_status,
            })
            continue

        home=fixture["open_home"]
        away=fixture["open_away"]
        source_aliases=aliases.get(league,{}).get("Open-Matchday",{})
        hk=source_aliases.get(home)
        ak=source_aliases.get(away)
        if not hk or not ak:
            skipped.append({
                "event_id":str(event["event_id"]),
                "reason":"UNRESOLVED_OPEN_MATCHDAY_TEAM_ALIAS",
                "home":home,"away":away,
                "home_alias_resolved":bool(hk),"away_alias_resolved":bool(ak),
            })
            continue

        readiness=team_history_readiness(history,league,hk,ak,kickoff)
        form=predict(history,league,hk,ak,"form") if readiness["ready"] else None
        # xG is evaluated only when each team's last-five history has complete xG.
        # The current normalized result feed has no xG, so this remains NULL today.
        xg=predict(history,league,hk,ak,"xg") if readiness["ready"] and readiness["xg_window_complete"] else None
        harman50=combine_harman50(form,xg)
        predictions={"form":form,"xg":xg,"harman50":harman50}

        if not any(predictions.values()):
            if not readiness["enough_history"]:
                reason="INSUFFICIENT_VERIFIED_HISTORY"
            elif not readiness["fresh_history"]:
                reason="STALE_TEAM_HISTORY"
            elif form is None and xg is None:
                reason="FORM_AND_XG_PREDICTIONS_UNAVAILABLE"
            elif form is None:
                reason="FORM_PREDICTION_UNAVAILABLE"
            else:
                reason="XG_HISTORY_INCOMPLETE"
            skipped.append({"event_id":str(event["event_id"]),"reason":reason,**readiness})
            continue

        slug=event.get("league_slug","league").replace(".","-")
        fid=f"{slug}-{event['event_id']}"
        source_capture_max=max(
            (r.get("source_capture_at_utc") for r in history if r.get("league")==league and r.get("source_capture_at_utc")),
            default=None,
        )
        payload={
          "forecast_id":fid,
          "created_at_utc":now.isoformat(),
          "kickoff_utc":kickoff.isoformat(),
          "input_cutoff_utc":now.isoformat(),
          "league":league,"home":home,"away":away,
          "source_event_id":str(event["event_id"]),
          "model_version":"repository-core-v1-research-only",
          "model_code_sha256":sha(ROOT/"offline_model_engine.py"),
          "lock_pipeline_code_sha256":sha(Path(__file__)),
          "source_snapshot_ids":[
            f"open-matchday-manifest:{op.get('created_at_utc')}:{sha(open_manifest_path)}",
            f"upstream-build-summary:{upstream_stamp}:{upstream_sha}",
            f"espn-manifest:{espn.get('created_at_utc')}:{sha(espn_path)}",
            f"reconciliation:{rec.get('created_at_utc')}:{sha(reconciliation_path)}",
            f"normalized-fixtures:{sha(normalized_fixtures_path)}",
            f"normalized-observations:{sha(normalized_observations_path)}",
            f"team-alias-registry:{sha(alias_registry_path)}",
            f"canonical-workbook:{sha(workbook)}",
          ],
          "predictions":predictions,
          "data_quality":{
            "fixture_identity":"MATCHED_BY_EXPLICIT_ALIAS_AND_DATE_ACROSS_TWO_SOURCES",
            "history_source":"OPEN_MATCHDAY_COMPLETED_RESULTS",
            "history_source_license_status":"RESTRICTED_NON_COMMERCIAL_RESEARCH",
            "history_source_capture_max_utc":source_capture_max,
            "upstream_build_generated_at_utc":upstream_stamp,
            "upstream_build_age_hours":round(upstream_age,2),
            "upstream_build_summary_sha256":upstream_sha,
            "league_result_source_status":league_status["status"],
            "league_latest_result_date":league_status["latest_result_date"],
            "league_latest_result_age_hours":league_status["latest_result_age_hours"],
            "league_overdue_unresolved_fixture_count":league_status["overdue_unresolved_fixture_count"],
            "minimum_prior_matches_per_team":readiness["minimum_prior_matches"],
            "maximum_team_history_age_days":readiness["maximum_history_age_days"],
            "home_prior_matches":readiness["home_prior_matches"],
            "away_prior_matches":readiness["away_prior_matches"],
            "home_last_prior_match_date":readiness["home_last_prior_match_date"],
            "away_last_prior_match_date":readiness["away_last_prior_match_date"],
            "home_history_age_days_at_kickoff":readiness["home_history_age_days"],
            "away_history_age_days_at_kickoff":readiness["away_history_age_days"],
            "last_five_xg_complete_both_teams":readiness["xg_window_complete"],
            "historical_xg":"AVAILABLE" if readiness["xg_window_complete"] else "NOT_AVAILABLE_IN_CURRENT_NORMALIZED_RESULT_FEED",
            "confirmed_lineups":"NOT_AVAILABLE",
            "injuries_suspensions":"NOT_AVAILABLE",
            "bookmaker_odds":"NOT_AVAILABLE",
            "referee_cards":"NOT_AVAILABLE",
            "same_day_history":"EXCLUDED",
            "model_scope":("FORM_XG_HARMAN50_SEPARATE" if form is not None and xg is not None
                           else "FORM_ONLY_WHEN_XG_UNAVAILABLE" if form is not None
                           else "XG_ONLY" if xg is not None else "NO_ELIGIBLE_MODEL_ARM"),
            "model_parity_to_v26_workbook":"NOT_VERIFIED",
            "production_release_status":"HOLD_RESEARCH_ONLY",
          }
        }
        try:
            lock_forecast(payload,now=now,root=lock_root or ROOT/"forecast_locks")
            created.append({"forecast_id":fid,"event_id":str(event["event_id"]),"models":["form"]})
        except FileExistsError:
            skipped.append({"event_id":str(event["event_id"]),"reason":"ALREADY_LOCKED"})

    return {
        "status":"OK","created":len(created),"skipped":len(skipped),
        "created_records":created,"skipped_records":skipped,
        "league_result_freshness":league_freshness,
        "unresolved_team_alias_count":len(unresolved_aliases),
        "unresolved_team_aliases":unresolved_aliases,
    }


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--reconciliation",default=str(ROOT/"reconciliation_reports"/"latest.json"))
    ap.add_argument("--espn",default=str(ROOT/"espn_snapshots"/"latest.json"))
    ap.add_argument("--open-manifest",default=str(ROOT/"data_snapshots"/"latest.json"))
    ap.add_argument("--normalized-fixtures",default=str(DEFAULT_FIXTURES))
    ap.add_argument("--normalized-observations",default=str(DEFAULT_OBSERVATIONS))
    ap.add_argument("--alias-registry",default=str(DEFAULT_ALIASES))
    ap.add_argument("--max-result-age-hours",type=float,default=72)
    ap.add_argument("--overdue-grace-hours",type=float,default=6)
    args=ap.parse_args()
    result=create_locks(
        args.workbook,args.reconciliation,args.espn,args.open_manifest,
        args.normalized_fixtures,args.normalized_observations,args.alias_registry,
        max_result_age_hours=args.max_result_age_hours,
        overdue_grace_hours=args.overdue_grace_hours,
    )
    out=ROOT/"forecast_locks"/"latest_run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
