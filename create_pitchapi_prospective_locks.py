#!/usr/bin/env python3
"""Create immutable PitchAPI-only pre-match locks from verified provider drafts."""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from forecast_locker import lock_forecast

LEAGUE_SLUGS={"Premier League":"eng-1","La Liga":"esp-1","Bundesliga":"ger-1","Serie A":"ita-1","Ligue 1":"fra-1"}
LEAGUE_PROVIDER_IDS={"Premier League":"l_4WFCIZ","La Liga":"l_0ErfuF","Bundesliga":"l_1Isor4","Serie A":"l_0ALvwF","Ligue 1":"l_3FJFUl"}

def utc(v):
    d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    if d.tzinfo is None: raise ValueError("timestamp must include timezone")
    return d.astimezone(timezone.utc)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def create_locks(draft_path,fixtures_path,matches_path,features_path,reconciliation_path,
                 now=None,max_hours_to_kickoff=48,lock_root=None):
    now=now or datetime.now(timezone.utc)
    draft=json.loads(Path(draft_path).read_text(encoding="utf-8"))
    if draft.get("schema")!="draft-not-locked": raise ValueError("Unexpected forecast draft schema")
    predictions={(x["league"],x["date"],x["home"],x["away"]):x for x in draft.get("forecasts",[])}
    features=json.loads(Path(features_path).read_text(encoding="utf-8"))
    feature_rows=features.get("team_strength",[])
    feature_index={(x.get("league"),x.get("team_id"),x.get("venue")):x for x in feature_rows}
    matches_hash=sha(matches_path); features_hash=sha(features_path); rec_hash=sha(reconciliation_path)
    created=[]; skipped=[]
    with Path(fixtures_path).open(encoding="utf-8-sig",newline="") as f:
        fixtures=list(csv.DictReader(f))
    for fx in fixtures:
        key=(fx.get("league"),fx.get("date"),fx.get("home"),fx.get("away"))
        pred=predictions.get(key)
        if not pred:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"NO_MATCHING_MODEL_DRAFT"}); continue
        try:
            kickoff=utc(fx["kickoff_utc"]); cutoff=utc(fx["input_cutoff_utc"])
        except Exception:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"INVALID_FIXTURE_TIME"}); continue
        hours=(kickoff-now).total_seconds()/3600
        if hours<=0:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"KICKOFF_PASSED"}); continue
        if hours>max_hours_to_kickoff:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"OUTSIDE_LOCK_WINDOW","hours_to_kickoff":round(hours,2)}); continue
        if cutoff>now or cutoff>=kickoff:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"INVALID_INPUT_CUTOFF"}); continue
        if pred.get("data_status")!="READY" or not all(isinstance(pred.get(k),dict) for k in ("form","xg","harman50")):
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"MODEL_TRACKS_NOT_READY","data_status":pred.get("data_status")}); continue
        if pred.get("provider_xg_status")!="ELIGIBLE" or pred.get("xg_source")!="pitchapi_team_last5":
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"PITCHAPI_XG_NOT_ELIGIBLE"}); continue
        home_feature=feature_index.get((fx["league"],fx["home_team_id"],"home"))
        away_feature=feature_index.get((fx["league"],fx["away_team_id"],"away"))
        if not home_feature or not away_feature:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"TEAM_FEATURE_ROW_MISSING"}); continue
        slug=LEAGUE_SLUGS.get(fx["league"])
        if not slug:
            skipped.append({"event_id":fx.get("espn_event_id"),"reason":"UNAPPROVED_LEAGUE"}); continue
        event_id=str(fx["espn_event_id"])
        payload={
          "forecast_id":f"pitchapi-free-{slug}-{event_id}",
          "source_event_id":event_id,
          "created_at_utc":now.isoformat().replace("+00:00","Z"),
          "input_cutoff_utc":cutoff.isoformat().replace("+00:00","Z"),
          "kickoff_utc":kickoff.isoformat().replace("+00:00","Z"),
          "league":fx["league"],"home":fx["home"],"away":fx["away"],
          "provider_league_id":LEAGUE_PROVIDER_IDS[fx["league"]],
          "home_team_id":fx["home_team_id"],"away_team_id":fx["away_team_id"],
          "model_version":"pitchapi-free-form-xg-harman50-v1",
          "source_snapshot_ids":[
            "pitchapi_match_history_sha256:"+matches_hash,
            "pitchapi_team_features_sha256:"+features_hash,
            "fixture_reconciliation_sha256:"+rec_hash,
            "pitchapi_home_team_feature_sha256:"+str(home_feature["source_snapshot_sha256"]),
            "pitchapi_away_team_feature_sha256:"+str(away_feature["source_snapshot_sha256"])
          ],
          "predictions":{"form":pred["form"],"xg":pred["xg"],"harman50":pred["harman50"]},
          "data_quality":{
            "fixture_identity":"MATCHED_ESPN_OPENMATCHDAY_RECONCILIATION",
            "form_history_source":"PITCHAPI_MATCH_SUMMARY_SCORES_ONLY",
            "xg_history_source":"PITCHAPI_SHOT_EXPECTED_GOALS_ONLY",
            "xg_team_feature_source":"PITCHAPI_ONLY_LAST5_VENUE_SPECIFIC",
            "xg_provider_model":"PITCHAPI",
            "npxg_status":"COMPLETE" if home_feature.get("npxg_complete") and away_feature.get("npxg_complete") else "MISSING_OR_INCOMPLETE",
            "confirmed_lineups":"NOT_AVAILABLE",
            "injuries_suspensions":"NOT_AVAILABLE",
            "bookmaker_odds":"NOT_AVAILABLE",
            "referee_cards":"NOT_AVAILABLE",
            "same_day_history":"EXCLUDED",
            "source_series_separation":"FORM_GOALS_AND_PITCHAPI_XG_SEPARATE_FROM_WORKBOOK_SPORTMONKS_XG_AND_XGMIND",
            "forecast_window_hours":max_hours_to_kickoff,
            "team_history_freshness":pred.get("history_freshness"),
            "provider_xg_status":pred.get("provider_xg_status"),
            "provider_league_id":LEAGUE_PROVIDER_IDS[fx["league"]],
            "home_team_id":fx["home_team_id"],"away_team_id":fx["away_team_id"],
            "home_feature_games":home_feature.get("games"),"away_feature_games":away_feature.get("games"),
            "home_feature_observed_at_utc":home_feature.get("observed_at_utc"),
            "away_feature_observed_at_utc":away_feature.get("observed_at_utc"),
            "home_feature_source_match_ids":home_feature.get("source_match_ids"),
            "away_feature_source_match_ids":away_feature.get("source_match_ids")
          }
        }
        record=lock_forecast(payload,now=now,root=lock_root or Path("/tmp/pitchapi_forecast_locks"))
        created.append(record)
    return {"schema":"pitchapi-forecast-locks-v1","created":len(created),"skipped":len(skipped),
            "max_hours_to_kickoff":max_hours_to_kickoff,"locks":created,"skipped_records":skipped}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--draft",required=True); p.add_argument("--fixtures",required=True)
    p.add_argument("--matches",required=True); p.add_argument("--features",required=True)
    p.add_argument("--reconciliation",required=True); p.add_argument("--out",required=True)
    p.add_argument("--max-hours-to-kickoff",type=int,default=48)
    p.add_argument("--lock-root",default="/tmp/pitchapi_forecast_locks")
    a=p.parse_args()
    result=create_locks(a.draft,a.fixtures,a.matches,a.features,a.reconciliation,
                        max_hours_to_kickoff=a.max_hours_to_kickoff,lock_root=a.lock_root)
    Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"created":result["created"],"skipped":result["skipped"],
                      "max_hours_to_kickoff":result["max_hours_to_kickoff"]}))

if __name__=="__main__": main()
