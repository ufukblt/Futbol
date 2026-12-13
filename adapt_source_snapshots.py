#!/usr/bin/env python3
"""Adapt existing Open-Matchday/ESPN snapshots into normalized fixture and observation tables.

No fuzzy matching or model imputation. Only existing reconciliation records marked MATCHED
are linked to ESPN IDs. Open-Matchday kickoff uses the repository's documented fixed UTC+1
convention; ESPN kickoff is retained separately as an observation for disagreement review.
"""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from canonical_match_id import canonical_match_id as build_canonical_match_id
from openfootball_reconciliation import canonical_team, load_registry

LEAGUES = ("Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1")
LEAGUE_IDS = {"Premier League":"premier_league","La Liga":"la_liga","Bundesliga":"bundesliga","Serie A":"serie_a","Ligue 1":"ligue_1"}
OPEN_OFFSET = timezone(timedelta(hours=1))
STAT_FIELDS = {
    "ft_home":"home_goals", "ft_away":"away_goals", "ht_home":"half_home_goals", "ht_away":"half_away_goals",
    "home_shots":"home_shots", "away_shots":"away_shots",
    "home_target":"home_shots_on_target", "away_target":"away_shots_on_target",
    "home_fouls":"home_fouls", "away_fouls":"away_fouls",
    "home_corners":"home_corners", "away_corners":"away_corners",
    "home_yellow":"home_yellow_cards", "away_yellow":"away_yellow_cards",
    "home_red":"home_red_cards", "away_red":"away_red_cards",
}

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def match_key(league, day, home, away):
    raw="|".join((league.strip(),day.strip(),home.strip(),away.strip()))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

def parse_primary_kickoff(day, clock):
    dt=datetime.fromisoformat(f"{day}T{clock}:00").replace(tzinfo=OPEN_OFFSET)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00","Z")

def canonical_fixture_identity(league, season, kickoff_utc, home, away, registry=None):
    """Build stable match/team IDs from source-scoped canonical teams and UTC kickoff."""
    registry = registry or load_registry()
    league_id = LEAGUE_IDS[league]
    home_key = canonical_team(league, "Open-Matchday", home, registry)
    away_key = canonical_team(league, "Open-Matchday", away, registry)
    home_team_id = f"{league_id}:{home_key}"
    away_team_id = f"{league_id}:{away_key}"
    match_id = build_canonical_match_id(league_id, season, kickoff_utc, home_team_id, away_team_id)
    return match_id, home_team_id, away_team_id


def derived_internal_row_id(source, snapshot_sha256, canonical_match_id, field):
    """Internal deterministic row ID; not represented as an upstream provider event ID."""
    payload = "|".join((source, snapshot_sha256 or "", canonical_match_id, field))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build(root: Path, out: Path):
    data_manifest=read_json(root/"data_snapshots/latest.json")
    espn_manifest=read_json(root/"espn_snapshots/latest.json")
    reconciliation=read_json(root/"reconciliation_reports/latest.json")
    alias_registry=load_registry()
    season_id=data_manifest.get("season")
    primary_license_status="RESTRICTED" if "non-commercial" in str(data_manifest.get("source_license_note","")).lower() else "UNKNOWN"
    espn_snapshot_records = {(str(x.get("league")), str(x.get("date"))): x
                             for x in espn_manifest.get("records", []) if x.get("status") == "FETCHED"}

    if data_manifest.get("source") != "open-matchday":
        raise ValueError("Unexpected primary fixture source")
    if espn_manifest.get("source") != "ESPN public site scoreboard API":
        raise ValueError("Unexpected ESPN source")
    if reconciliation.get("schema") != "fixture-reconciliation-v2":
        raise ValueError("freshness-aware fixture-reconciliation-v2 is required; legacy candidate reports are not model eligible")
    if reconciliation.get("open_matchday_snapshot_status") != "FRESH" or reconciliation.get("espn_snapshot_status") != "FRESH":
        raise ValueError("Both Open-Matchday and ESPN snapshots must be FRESH before reconciliation links are used")
    if not season_id:
        raise ValueError("source manifest season is required for canonical match identity")


    fetched={(r.get("league"),r.get("dataset")):r for r in data_manifest.get("records",[])
             if r.get("status")=="FETCHED"}
    rec_index={}
    rec_status_index={}
    for r in reconciliation.get("records",[]):
        key=(r.get("league"),r.get("open_date"),r.get("open_home"),r.get("open_away"))
        if key in rec_status_index:
            raise ValueError(f"duplicate reconciliation key: {key}")
        rec_status_index[key]=r
        if r.get("status")=="MATCHED":
            delta = r.get("kickoff_delta_minutes")
            try:
                eligible_delta = delta is not None and abs(float(delta)) <= 15
            except (TypeError, ValueError):
                eligible_delta = False
            if eligible_delta:
                rec_index[key]=r

    fixture_rows=[]
    observation_rows=[]
    fixture_sources={}
    for league in LEAGUES:
        fmeta=fetched.get((league,"fixtures"))
        if not fmeta:
            continue
        fixture_path=root/"data_snapshots"/fmeta["snapshot_dir"]/fmeta["file"]
        if not fixture_path.exists():
            raise FileNotFoundError(f"missing fixture snapshot: {fixture_path}")
        fixture_sources[league]=fmeta
        fixtures=read_csv(fixture_path)
        results_meta=fetched.get((league,"results"))
        results=[]
        if results_meta:
            results_path=root/"data_snapshots"/results_meta["snapshot_dir"]/results_meta["file"]
            if results_path.exists():
                results=read_csv(results_path)
        result_index={}
        for rr in results:
            k=(rr.get("date",""),rr.get("home",""),rr.get("away",""))
            if k in result_index:
                raise ValueError(f"duplicate exact result key: {league} {k}")
            result_index[k]=rr

        fixture_index={}
        for row in fixtures:
            day=(row.get("date") or "").strip()
            clock=(row.get("time") or "").strip()
            home=(row.get("home") or "").strip()
            away=(row.get("away") or "").strip()
            if not all((day,clock,home,away)):
                continue
            k=(day,home,away)
            if k in fixture_index:
                raise ValueError(f"duplicate exact fixture key: {league} {k}")
            fixture_index[k]=row

        # Union upcoming fixture rows and completed result rows. Result rows often no longer
        # appear in the upcoming fixture feed, so they must still enter the common match table.
        match_rows={}
        for k,row in fixture_index.items():
            match_rows[k]={"fixture":row,"result":result_index.get(k)}
        for k,rr in result_index.items():
            if k not in match_rows:
                match_rows[k]={"fixture":rr,"result":rr}

        for (day,home,away),pair in match_rows.items():
            row=pair["fixture"]
            rr=pair["result"]
            clock=(row.get("time") or (rr.get("time") if rr else "") or "").strip()
            if not all((day,clock,home,away)):
                continue
            key=match_key(league,day,home,away)
            rec_key=(league,day,home,away)
            rec=rec_index.get(rec_key)
            rec_status=rec_status_index.get(rec_key)
            kickoff=parse_primary_kickoff(day,clock)
            canonical_id,home_team_id,away_team_id=canonical_fixture_identity(league,season_id,kickoff,home,away,alias_registry)
            fixture_rows.append({
                "match_key":key,"canonical_match_id":canonical_id,"league":league,"season_id":season_id,
                "home_team_id":home_team_id,"away_team_id":away_team_id,"kickoff_utc":kickoff,
                "internal_row_id":derived_internal_row_id("open-matchday",fmeta.get("sha256",""),canonical_id,"fixture"),
                "event_at_utc":kickoff,"captured_at_utc":fmeta.get("retrieved_at_utc",""),
                "observed_at_utc":fmeta.get("retrieved_at_utc",""),"observed_at_utc":fmeta.get("retrieved_at_utc",""),"observed_at_utc":fmeta.get("retrieved_at_utc",""),
                "license_status":primary_license_status,"validation_status":"UNVERIFIED_PRIMARY_SOURCE",
                "home_team":home,"away_team":away,
                "match_status":"COMPLETED" if rr and (rr.get("ft_home") or "").strip()!="" and (rr.get("ft_away") or "").strip()!="" else "SCHEDULED_OR_UNKNOWN",
                "is_completed":"true" if rr and (rr.get("ft_home") or "").strip()!="" and (rr.get("ft_away") or "").strip()!="" else "false",
                "primary_source":"open-matchday",
                "primary_snapshot_sha256":fmeta.get("sha256",""),
                "primary_retrieved_at_utc":fmeta.get("retrieved_at_utc",""),
                "primary_source_content_updated_at_utc":fmeta.get("upstream_build_generated_at_utc",""),
                "primary_source_content_sha256":fmeta.get("upstream_build_summary_sha256",""),
                "primary_source_content_freshness_status":fmeta.get("upstream_build_freshness_status","UNKNOWN"),
                "primary_upstream_latest_result_date":fmeta.get("upstream_latest_result_date",""),
                "espn_event_id":rec.get("espn_event_id","") if rec else "",
                "espn_kickoff_utc":rec.get("espn_kickoff_utc","") if rec else "",
                "espn_match_status":rec_status.get("status") if rec_status else "NOT_IN_RECONCILIATION_WINDOW",
                "espn_reconciliation_eligible":"true" if rec_status else "false",
                "kickoff_delta_minutes":rec.get("kickoff_delta_minutes","") if rec else "",
            })
            observation_rows.append({"match_key":key,"canonical_match_id":canonical_id,"source":"open-matchday","field":"fixture",
                "value":f"{home} vs {away}","internal_row_id":derived_internal_row_id("open-matchday",fmeta.get("sha256",""),canonical_id,"fixture"),
                "event_at_utc":kickoff,"captured_at_utc":fmeta.get("retrieved_at_utc",""),"observed_at_utc":fmeta.get("retrieved_at_utc",""),
                "license_status":primary_license_status,"data_status":"UNVERIFIED","validation_status":"UNVERIFIED_PRIMARY_SOURCE",
                "evidence_status":"SOURCE_FIXTURE","source_event_id":"","source_url":fmeta.get("url",""),
                "snapshot_sha256":fmeta.get("sha256","")})
            if rec:
                espn_day = str(rec.get("espn_kickoff_utc") or "")[:10].replace("-", "")
                espn_meta = espn_snapshot_records.get((league, espn_day), {})
                espn_sha = espn_meta.get("sha256", "")
                espn_url = espn_meta.get("url", "")
                espn_captured = espn_meta.get("retrieved_at_utc") or espn_manifest.get("created_at_utc", "")
                observation_rows.append({"match_key":key,"canonical_match_id":canonical_id,"source":"espn","field":"espn_event_id",
                    "value":rec.get("espn_event_id",""),"internal_row_id":derived_internal_row_id("espn",espn_sha,canonical_id,"espn_event_id"),
                    "event_at_utc":rec.get("espn_kickoff_utc",""),"captured_at_utc":espn_captured,"observed_at_utc":espn_captured,
                    "license_status":"UNKNOWN","data_status":"UNVERIFIED","validation_status":"EXACT_FIXTURE_CROSSCHECK_ONLY",
                    "evidence_status":"STRICT_MATCHED_FRESH","source_event_id":rec.get("espn_event_id",""),
                    "source_url":espn_url,"snapshot_sha256":espn_sha})
                observation_rows.append({"match_key":key,"canonical_match_id":canonical_id,"source":"espn","field":"espn_kickoff_utc",
                    "value":rec.get("espn_kickoff_utc",""),"internal_row_id":derived_internal_row_id("espn",espn_sha,canonical_id,"espn_kickoff_utc"),
                    "event_at_utc":rec.get("espn_kickoff_utc",""),"captured_at_utc":espn_captured,"observed_at_utc":espn_captured,
                    "license_status":"UNKNOWN","data_status":"UNVERIFIED","validation_status":"KICKOFF_CROSSCHECK_ONLY",
                    "evidence_status":"KICKOFF_CROSSCHECK_ONLY","source_event_id":rec.get("espn_event_id",""),
                    "source_url":espn_url,"snapshot_sha256":espn_sha})

            if rr:
                for source_col,field in STAT_FIELDS.items():
                    value=(rr.get(source_col) or "").strip()
                    if value=="":
                        continue
                    observation_rows.append({"match_key":key,"canonical_match_id":canonical_id,"source":"open-matchday","field":field,
                        "value":value,"internal_row_id":derived_internal_row_id("open-matchday",results_meta.get("sha256",""),canonical_id,field),
                        "event_at_utc":kickoff,"captured_at_utc":results_meta.get("retrieved_at_utc",""),"observed_at_utc":results_meta.get("retrieved_at_utc",""),
                        "license_status":primary_license_status,"data_status":"UNVERIFIED","validation_status":"UNVERIFIED_SOURCE_STAT",
                        "evidence_status":"COMPLETED_MATCH_STAT","source_event_id":"",
                        "source_url":results_meta.get("url",""),"snapshot_sha256":results_meta.get("sha256",""),
                        "upstream_latest_result_date":results_meta.get("upstream_latest_result_date",""),
                        "upstream_build_generated_at_utc":results_meta.get("upstream_build_generated_at_utc",""),
                        "upstream_build_summary_sha256":results_meta.get("upstream_build_summary_sha256",""),
                        "upstream_build_freshness_status":results_meta.get("upstream_build_freshness_status","UNKNOWN")})

    if not fixture_rows:
        raise ValueError("No fixtures adapted; verify latest manifests and snapshot files")
    fixture_rows.sort(key=lambda r:(r["league"],r["kickoff_utc"],r["home_team"],r["away_team"]))
    observation_rows.sort(key=lambda r:(r["match_key"],r["source"],r["field"],r.get("observed_at_utc",r.get("captured_at_utc",""))))

    expected=[]
    expected_fields={
        "open-matchday":["fixture","home_goals","away_goals","home_shots","away_shots",
            "home_shots_on_target","away_shots_on_target","home_fouls","away_fouls",
            "home_corners","away_corners","home_yellow_cards","away_yellow_cards","home_red_cards","away_red_cards"],
        "espn":["espn_event_id","espn_kickoff_utc"],
        "pitchapi":["xg","xga","shots","shots_on_target","big_chances","probable_lineup","confirmed_lineup"],
        "strikerapi":["odds","odds_movement","lineup","availability"],
        "manual":["injury","suspension","probable_lineup"],
    }
    for league in LEAGUES:
        for source,fields in expected_fields.items():
            for field in fields:
                scope_column=("espn_reconciliation_eligible" if source=="espn" else
                              ("is_completed" if source=="open-matchday" and field not in {"fixture"} else ""))
                expected.append({"league":league,"source":source,"field":field,"scope_column":scope_column})

    out.mkdir(parents=True,exist_ok=True)
    fixture_path=out/"normalized_fixtures.csv"
    observation_path=out/"normalized_observations.csv"
    expected_path=out/"expected_source_field_matrix.csv"
    write_csv(fixture_path,fixture_rows,list(fixture_rows[0]))
    obs_fields=["match_key","canonical_match_id","source","field","value","source_record_id","internal_row_id","event_at_utc","captured_at_utc","license_status","data_status","validation_status","observed_at_utc","evidence_status","source_event_id","source_url","snapshot_sha256","upstream_latest_result_date","upstream_build_generated_at_utc","upstream_build_summary_sha256","upstream_build_freshness_status"]
    write_csv(observation_path,observation_rows,obs_fields)
    write_csv(expected_path,expected,["league","source","field","scope_column"])

    summary={
        "schema":"normalized-source-adapter-run-v1",
        "generated_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
        "primary_snapshot_utc":data_manifest.get("created_at_utc"),
        "primary_upstream_build_summary":data_manifest.get("upstream_build_summary", {}),
        "espn_snapshot_utc":espn_manifest.get("created_at_utc"),
        "reconciliation_utc":reconciliation.get("created_at_utc"),
        "fixture_count":len(fixture_rows),
        "league_counts":{l:sum(x["league"]==l for x in fixture_rows) for l in LEAGUES},
        "espn_matched":sum(bool(x["espn_event_id"]) for x in fixture_rows),
        "espn_reconciliation_eligible":sum(x["espn_reconciliation_eligible"]=="true" for x in fixture_rows),
        "espn_not_reconciled":sum(x["espn_reconciliation_eligible"]!="true" for x in fixture_rows),
        "observation_count":len(observation_rows),
        "source_field_matrix_rows":len(expected),
        "outputs":{
            "fixtures":str(fixture_path),"observations":str(observation_path),"expected_matrix":str(expected_path)
        },
        "policy":"No fuzzy joins; no inference; source IDs remain separate; ESPN match only from existing MATCHED reconciliation; xG/lineups/injuries/odds remain absent until source adapters provide verified records."
    }
    (out/"adapter_manifest.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".",help="Repository root containing source snapshot folders")
    p.add_argument("--out",default="normalized_data")
    a=p.parse_args()
    result=build(Path(a.root),Path(a.out))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
