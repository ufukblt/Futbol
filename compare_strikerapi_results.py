#!/usr/bin/env python3
"""Strict score reconciliation: Open-Matchday completed results vs StrikerAPI list_games.
No fuzzy matching, no imputation, and no stale-source comparisons.
"""
from __future__ import annotations
import argparse,csv,json,re,unicodedata
from datetime import datetime,timedelta,timezone
from pathlib import Path

def utc(v):
    try: d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    except (TypeError,ValueError): return None
    if d.tzinfo is None or d.utcoffset() is None:return None
    return d.astimezone(timezone.utc)

def norm(v):
    s=unicodedata.normalize("NFKD",str(v or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+"," ",s.casefold()).strip()

def truth(v): return str(v or "").strip().casefold() in {"1","true","yes","y"}

def read_csv(path):
    with open(path,encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))

def load_primary(fixtures_path,observations_path):
    obs={}
    for r in read_csv(observations_path):
        if r.get("source")!="open-matchday" or r.get("evidence_status")!="COMPLETED_MATCH_STAT":continue
        if r.get("field") not in {"home_goals","away_goals"}:continue
        obs.setdefault(r.get("match_key"),{})[r["field"]]=r
    rows=[]
    for f in read_csv(fixtures_path):
        if not truth(f.get("is_completed")) and str(f.get("match_status","")).upper()!="COMPLETED":continue
        fields=obs.get(f.get("match_key"),{})
        h=fields.get("home_goals");a=fields.get("away_goals")
        if not h or not a:continue
        try: hg=int(float(h["value"]));ag=int(float(a["value"]))
        except (TypeError,ValueError):continue
        home_stamp=utc(h.get("observed_at_utc"))
        away_stamp=utc(a.get("observed_at_utc"))
        fixture_digest=f.get("primary_snapshot_sha256")
        home_digest=h.get("snapshot_sha256")
        away_digest=a.get("snapshot_sha256")
        rows.append({"match_key":f.get("match_key"),"league":f.get("league"),
            "kickoff_utc":f.get("kickoff_utc"),"home_team":f.get("home_team"),
            "away_team":f.get("away_team"),"home_goals":hg,"away_goals":ag,
            "home_observed_at_utc":home_stamp.isoformat().replace("+00:00","Z") if home_stamp else None,
            "away_observed_at_utc":away_stamp.isoformat().replace("+00:00","Z") if away_stamp else None,
            "fixture_snapshot_sha256":fixture_digest,
            "result_snapshot_sha256":home_digest if home_digest==away_digest else None,
            "primary_source_content_updated_at_utc":f.get("primary_source_content_updated_at_utc"),
            "primary_source_content_sha256":f.get("primary_source_content_sha256"),
            "primary_source_content_freshness_status":f.get("primary_source_content_freshness_status"),
            "primary_latest_result_date_home":h.get("upstream_latest_result_date"),
            "primary_latest_result_date_away":a.get("upstream_latest_result_date"),
            "source_url_home":h.get("source_url"),"source_url_away":a.get("source_url")})
    return rows

def load_status(path):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if "data" in data and "datasets" not in data:data=data["data"]
    if "data" in data and isinstance(data["data"],dict):data=data["data"]
    return data

def compare(provider_path,fixtures_path,observations_path,status_path,now=None,
            primary_max_age_hours=72,provider_max_age_hours=36,kickoff_tolerance_minutes=15):
    now=now or datetime.now(timezone.utc)
    primary=load_primary(fixtures_path,observations_path)
    provider=read_csv(provider_path)
    status=load_status(status_path)
    datasets={x.get("dataset"):x for x in status.get("datasets",[]) if isinstance(x,dict)}
    games_status=datasets.get("games",{})
    games_updated=utc(games_status.get("last_updated"))
    status_as_of=utc(status.get("as_of"))
    primary_stamps=[utc(t) for x in primary for t in (x.get("home_observed_at_utc"),x.get("away_observed_at_utc"))]
    primary_content_stamps=[utc(x.get("primary_source_content_updated_at_utc")) for x in primary]
    provider_stamps=[utc(x.get("retrieved_at_utc")) for x in provider]
    primary_latest_dates={}
    primary_latest_dates_complete=bool(primary)
    for x in primary:
        dates=[]
        for key in ("primary_latest_result_date_home","primary_latest_result_date_away"):
            value=x.get(key)
            try:
                parsed=datetime.strptime(str(value),"%Y-%m-%d").date() if value else None
            except ValueError:
                parsed=None
            dates.append(parsed)
        if any(value is None for value in dates) or dates[0]!=dates[1]:
            primary_latest_dates_complete=False
            continue
        league=x.get("league")
        if league in primary_latest_dates:
            primary_latest_dates[league]=max(primary_latest_dates[league],dates[0])
        else:
            primary_latest_dates[league]=dates[0]
    provider_latest_dates={}
    for row in provider:
        kickoff=utc(row.get("kickoff_utc"))
        league=row.get("league")
        if kickoff is not None and league:
            day=kickoff.date()
            provider_latest_dates[league]=max(provider_latest_dates.get(league,day),day)
    latest_result_lag_days={
        league:(provider_latest_dates[league]-day).days
        for league,day in primary_latest_dates.items() if league in provider_latest_dates
    }
    primary_times_complete=bool(primary) and all(x is not None for x in primary_stamps)
    primary_content_times_complete=bool(primary) and len(primary_content_stamps)==len(primary) and all(x is not None for x in primary_content_stamps)
    provider_times_complete=bool(provider) and len(provider_stamps)==len(provider) and all(x is not None for x in provider_stamps)
    primary_stamps=[x for x in primary_stamps if x]
    primary_content_stamps=[x for x in primary_content_stamps if x]
    provider_stamps=[x for x in provider_stamps if x]
    primary_age=(now-min(primary_stamps)).total_seconds()/3600 if primary_times_complete else None
    primary_content_age=(now-min(primary_content_stamps)).total_seconds()/3600 if primary_content_times_complete else None
    provider_age=(now-min(provider_stamps)).total_seconds()/3600 if provider_times_complete else None
    games_age=(now-games_updated).total_seconds()/3600 if games_updated else None
    gates={
      "games_dataset_fresh":games_status.get("status")=="fresh" and games_age is not None and -0.1<=games_age<=provider_max_age_hours,
      "provider_snapshot_recent":provider_age is not None and -0.1<=provider_age<=1,
      "primary_snapshot_fresh":primary_times_complete and primary_age is not None and -0.1<=primary_age<=primary_max_age_hours,
      "primary_source_content_fresh":primary_content_times_complete and primary_content_age is not None and -0.1<=primary_content_age<=primary_max_age_hours and all(x.get("primary_source_content_freshness_status")=="FRESH" for x in primary),
      "primary_source_content_provenance":bool(primary) and all(len(str(x.get("primary_source_content_sha256") or ""))==64 for x in primary),
      "primary_latest_result_date_fresh":primary_latest_dates_complete and bool(primary_latest_dates) and all(
          0 <= (now.date()-day).days <= max(0, int(primary_max_age_hours // 24)-1)
          for day in primary_latest_dates.values()),
      "primary_latest_result_date_not_behind_provider":primary_latest_dates_complete and bool(primary_latest_dates) and all(
          league in provider_latest_dates and latest_result_lag_days.get(league,0)<=0 for league in primary_latest_dates),
      "provider_snapshot_timestamps_complete":provider_times_complete,
      "provider_status_timestamp_valid":status_as_of is not None and -0.1<=(now-status_as_of).total_seconds()/3600<=1,
      "provider_results_have_sha":bool(provider) and all(len(str(x.get("source_response_sha256") or ""))==64 for x in provider),
      "primary_provenance_complete":bool(primary) and all(
          len(str(x.get("fixture_snapshot_sha256") or ""))==64
          and len(str(x.get("result_snapshot_sha256") or ""))==64
          and x.get("source_url_home") and x.get("source_url_away")
          and x.get("home_observed_at_utc")==x.get("away_observed_at_utc") for x in primary),
    }
    if not all(gates.values()):
        return {"schema":"provider-score-reconciliation-v1","status":"BLOCKED_SOURCE_FRESHNESS",
            "freshness_gates":gates,"primary_latest_result_dates":{k:v.isoformat() for k,v in primary_latest_dates.items()},"provider_latest_result_dates":{k:v.isoformat() for k,v in provider_latest_dates.items()},"latest_result_lag_days":latest_result_lag_days,"games_dataset_status":games_status.get("status"),
            "games_last_updated":games_status.get("last_updated"),"games_age_hours":games_age,
            "primary_age_hours":primary_age,"primary_source_content_age_hours":primary_content_age,"provider_response_age_hours":provider_age,
            "open_matchday_completed_rows":len(primary),"provider_result_rows":len(provider),
            "matched":0,"score_agreements":0,"score_conflicts":0,
            "note":"No score comparison is accepted when either source is stale or provenance is missing."}
    used=set();records=[];counts={"MATCHED_SCORE_AGREEMENT":0,"MATCHED_SCORE_CONFLICT":0,
        "UNMATCHED":0,"AMBIGUOUS":0,"KICKOFF_CONFLICT":0}
    for f in primary:
        fk=(f["league"],norm(f["home_team"]),norm(f["away_team"]))
        candidates=[(i,p) for i,p in enumerate(provider)
                    if (p.get("league"),norm(p.get("home_team")),norm(p.get("away_team")))==fk]
        fkick=utc(f.get("kickoff_utc"))
        timed=[]
        for i,p in candidates:
            pkick=utc(p.get("kickoff_utc"))
            if fkick and pkick:
                delta=abs((pkick-fkick).total_seconds())/60
                if delta<=kickoff_tolerance_minutes:timed.append((i,p,delta))
        if len(timed)>1:
            state="AMBIGUOUS"
        elif len(timed)==1:
            i,p,delta=timed[0];used.add(i)
            same=int(p["home_goals"])==f["home_goals"] and int(p["away_goals"])==f["away_goals"]
            state="MATCHED_SCORE_AGREEMENT" if same else "MATCHED_SCORE_CONFLICT"
        elif candidates:
            state="KICKOFF_CONFLICT"
        else:
            state="UNMATCHED"
        counts[state]+=1
        records.append({"match_key":f["match_key"],"league":f["league"],"home_team":f["home_team"],
            "away_team":f["away_team"],"status":state})
    provider_only=len(provider)-len(used)
    matched=counts["MATCHED_SCORE_AGREEMENT"]+counts["MATCHED_SCORE_CONFLICT"]
    return {"schema":"provider-score-reconciliation-v1",
        "status":("NO_COMPARABLE_MATCHES" if matched==0 else ("VERIFIED_WITH_SCORE_CONFLICTS" if counts["MATCHED_SCORE_CONFLICT"] else "VERIFIED_NO_SCORE_CONFLICTS")),
        "freshness_gates":gates,"primary_latest_result_dates":{k:v.isoformat() for k,v in primary_latest_dates.items()},"provider_latest_result_dates":{k:v.isoformat() for k,v in provider_latest_dates.items()},"latest_result_lag_days":latest_result_lag_days,"games_dataset_status":games_status.get("status"),
        "games_last_updated":games_status.get("last_updated"),"games_age_hours":games_age,
        "primary_age_hours":primary_age,"primary_source_content_age_hours":primary_content_age,"provider_response_age_hours":provider_age,
        "open_matchday_completed_rows":len(primary),"provider_result_rows":len(provider),
        "matched":matched,"score_agreements":counts["MATCHED_SCORE_AGREEMENT"],
        "score_conflicts":counts["MATCHED_SCORE_CONFLICT"],
        "unmatched":counts["UNMATCHED"],"ambiguous":counts["AMBIGUOUS"],
        "kickoff_conflicts":counts["KICKOFF_CONFLICT"],"provider_only":provider_only,
        "coverage_pct":round(100*matched/len(primary),2) if primary else None,
        "records":records,
        "limitations":["Exact normalized team names only; no fuzzy matching or guessed aliases.",
          "StrikerAPI documents itself as an independent provider but does not publish a per-dataset upstream source list.",
          "A provider-level score match is not proof of independent upstream source lineage.",
          "Only fresh source snapshots are compared; unmatched is not a score conflict."]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--provider-results",required=True);p.add_argument("--fixtures",required=True)
    p.add_argument("--observations",required=True);p.add_argument("--provider-status",required=True)
    p.add_argument("--out",required=True);a=p.parse_args()
    r=compare(a.provider_results,a.fixtures,a.observations,a.provider_status)
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="records"},ensure_ascii=False,indent=2))
    return 0 if r["status"].startswith("VERIFIED_") else 2
if __name__=="__main__":raise SystemExit(main())
