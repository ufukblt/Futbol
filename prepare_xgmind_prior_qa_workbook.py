#!/usr/bin/env python3
"""Build an isolated XGMind 2025/26 xG-prior QA workbook.

All 2026/27 target xG values are cleared so the test uses only completed
2025/26 XGMind xG as pre-season history. The canonical workbook is never edited.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from offline_model_engine import load_matches, normalize_name

LEAGUES = {
    "Premier League": "England",
    "La Liga": "Spain",
    "Bundesliga": "Germany",
    "Serie A": "Italy",
    "Ligue 1": "France",
}
HISTORY_FROM = date(2025, 7, 1)
HISTORY_TO = date(2026, 7, 1)
EVALUATION_FROM = date(2026, 7, 1)

# Exact source-name crosswalk for 2025/26 XGMind rows to 2026/27 canonical
# team keys. Newly promoted clubs deliberately have no prior-season alias.
XGMIND_SOURCE_ALIASES = {
    ("Premier League", "Tottenham"): "Spurs",
    ("La Liga", "Atletico Madrid"): "Atletico de Madrid",
    ("La Liga", "Celta Vigo"): "Celta",
    ("La Liga", "Alaves"): "Deportivo Alaves",
    ("Bundesliga", "Bayer Leverkusen"): "Bayer 04 Leverkusen",
    ("Bundesliga", "Bayern München"): "Bayern Munchen",
    ("Bundesliga", "1899 Hoffenheim"): "TSG Hoffenheim",
    ("Serie A", "AS Roma"): "Roma",
    ("Ligue 1", "Angers"): "Angers SCO",
    ("Ligue 1", "Lille"): "LOSC Lille",
    ("Ligue 1", "Lyon"): "Olympique Lyonnais",
    ("Ligue 1", "Marseille"): "Olympique Marseille",
    ("Ligue 1", "Estac Troyes"): "Troyes",
}


def read_aliases(workbook: Path) -> dict:
    wb=load_workbook(workbook,read_only=True,data_only=True)
    aliases={}
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        values=list(wb["Takim_Adi_Denetimi"].iter_rows(values_only=True))
        if values:
            idx={str(v).strip():i for i,v in enumerate(values[0]) if v is not None}
            required=("Lig","Kaynak takım adı","Standart eşleşme anahtarı")
            if all(k in idx for k in required):
                for row in values[1:]:
                    if all(row[idx[k]] is not None for k in required):
                        aliases[(str(row[idx["Lig"]]),str(row[idx["Kaynak takım adı"]]))]=str(row[idx["Standart eşleşme anahtarı"]])
    wb.close()
    return aliases


def parse_excel_date(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    if isinstance(value,str): return date.fromisoformat(value[:10])
    raise ValueError(f"Unsupported workbook date value: {value!r}")


def prepare(workbook:Path,history_csv:Path,output:Path,
            evaluation_from:date=EVALUATION_FROM) -> dict:
    canonical_before=hashlib.sha256(workbook.read_bytes()).hexdigest()
    aliases=read_aliases(workbook)
    aliases.update(XGMIND_SOURCE_ALIASES)
    loaded=load_matches(workbook)
    targets=[r for r in loaded if r["date"]>=evaluation_from]
    current_teams={league:set() for league in LEAGUES}
    for row in targets:
        if row["league"] in current_teams:
            current_teams[row["league"]].update((normalize_name(row["home_key"]),normalize_name(row["away_key"])))
    missing_target_leagues=[league for league,teams in current_teams.items() if not teams]
    if missing_target_leagues:
        raise ValueError(f"Current-season target teams missing from workbook: {missing_target_leagues}")

    fields={"match_id","match_date","league","country","home_team","away_team","home_score","away_score","xg_home","xg_away","data_provider"}
    raw=[];seen_ids=set();seen_keys=set();seen_source_keys=set()
    with history_csv.open("r",encoding="utf-8-sig",newline="") as handle:
        reader=csv.DictReader(handle)
        if not fields.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"XGMind CSV missing columns: {sorted(fields-set(reader.fieldnames or []))}")
        for row in reader:
            league=row["league"]
            if league not in LEAGUES or row["country"]!=LEAGUES[league]:
                continue
            day=date.fromisoformat(row["match_date"][:10])
            if not (HISTORY_FROM<=day<HISTORY_TO):
                continue
            if row["data_provider"].rstrip("/")!="https://xgmind.com":
                raise ValueError("Unexpected XGMind data_provider value")
            match_id=row["match_id"].strip()
            if not match_id or match_id in seen_ids:
                raise ValueError(f"Duplicate or empty XGMind match_id: {match_id}")
            seen_ids.add(match_id)
            home=row["home_team"].strip();away=row["away_team"].strip()
            home_key=normalize_name(aliases.get((league,home),home))
            away_key=normalize_name(aliases.get((league,away),away))
            source_key=(day.isoformat(),league,home_key,away_key)
            if source_key in seen_source_keys:
                raise ValueError(f"Duplicate XGMind source match key: {source_key}")
            seen_source_keys.add(source_key)
            # Retain the complete five-league prior season so league xG
            # baselines are not biased by filtering out relegated/promoted clubs.
            key=(day.isoformat(),league,home_key,away_key)
            if key in seen_keys:
                raise ValueError(f"Duplicate XGMind canonical match key: {key}")
            seen_keys.add(key)
            if row["home_score"]=="" or row["away_score"]=="" or row["xg_home"]=="" or row["xg_away"]=="":
                raise ValueError(f"Incomplete score/xG in XGMind prior row: {match_id}")
            xgh=float(row["xg_home"]);xga=float(row["xg_away"])
            if xgh<0 or xga<0:
                raise ValueError(f"Negative xG in XGMind prior row: {match_id}")
            raw.append({
                "date":day,"league":league,"home":home,"away":away,
                "home_goals":int(row["home_score"]),"away_goals":int(row["away_score"]),
                "home_xg":xgh,"away_xg":xga,"match_id":match_id,
            })

    # Verify the source's full five-league 2025/26 cohort before appending the
    # subset relevant to current-season teams.
    expected={"Premier League":379,"La Liga":379,"Bundesliga":306,"Serie A":380,"Ligue 1":306}
    all_source_counts=Counter()
    with history_csv.open("r",encoding="utf-8-sig",newline="") as handle:
        for row in csv.DictReader(handle):
            league=row.get("league")
            if league in LEAGUES and row.get("country")==LEAGUES[league]:
                day=date.fromisoformat(row["match_date"][:10])
                if HISTORY_FROM<=day<HISTORY_TO:
                    all_source_counts[league]+=1
    if dict(all_source_counts)!=expected:
        raise ValueError(f"XGMind five-league cohort changed; expected {expected}, got {dict(all_source_counts)}")

    # Existing workbook is current-season-only; reject any historical overlap.
    if any(r["date"]<evaluation_from for r in loaded):
        raise ValueError("Base QA workbook already contains prior-season rows; refusing provider mix/duplicates")

    wb=load_workbook(workbook)
    if "Mac_Duzeyi" not in wb.sheetnames:
        raise ValueError("Mac_Duzeyi sheet missing")
    ws=wb["Mac_Duzeyi"]
    headers=[str(c.value).strip() if c.value is not None else "" for c in ws[1]]
    required_headers=["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"]
    missing=[x for x in required_headers if x not in headers]
    if missing: raise ValueError(f"QA workbook missing columns: {missing}")
    idx={x:headers.index(x) for x in required_headers}
    source_col=next((headers.index(x) for x in ("Veri Kaynağı","Kaynak","Source") if x in headers),None)
    season_col=next((headers.index(x) for x in ("Sezon","Season") if x in headers),None)

    # Add only the exact XGMind source-name mappings to this disposable QA copy.
    # The canonical workbook and its alias registry remain untouched.
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        alias_ws=wb["Takim_Adi_Denetimi"]
    else:
        alias_ws=wb.create_sheet("Takim_Adi_Denetimi")
        alias_ws.append(["Lig","Kaynak takım adı","Standart eşleşme anahtarı"])
    alias_values=list(alias_ws.iter_rows(values_only=True))
    alias_header={str(v).strip():i for i,v in enumerate(alias_values[0]) if v is not None} if alias_values else {}
    required_alias=("Lig","Kaynak takım adı","Standart eşleşme anahtarı")
    if not all(k in alias_header for k in required_alias):
        raise ValueError("Takim_Adi_Denetimi is missing required alias columns")
    existing_alias_rows={}
    for rownum,row in enumerate(alias_values[1:],start=2):
        if row[alias_header["Lig"]] is not None and row[alias_header["Kaynak takım adı"]] is not None:
            existing_alias_rows[(str(row[alias_header["Lig"]]),str(row[alias_header["Kaynak takım adı"]]))]=rownum
    aliases_added=[]
    for (league,source_name),standard_name in sorted(XGMIND_SOURCE_ALIASES.items()):
        pair=(league,source_name)
        if pair in existing_alias_rows:
            rownum=existing_alias_rows[pair]
            old_standard=alias_ws.cell(rownum,alias_header["Standart eşleşme anahtarı"]+1).value
            if normalize_name(old_standard or "")==normalize_name(standard_name):
                continue
            alias_ws.cell(rownum,alias_header["Standart eşleşme anahtarı"]+1).value=standard_name
            action="corrected"
        else:
            values=[None]*(max(alias_header.values())+1)
            values[alias_header["Lig"]]=league
            values[alias_header["Kaynak takım adı"]]=source_name
            values[alias_header["Standart eşleşme anahtarı"]]=standard_name
            alias_ws.append(values)
            action="added"
        aliases_added.append({"league":league,"source_name":source_name,
                              "canonical_key":normalize_name(standard_name),"action":action})

    cleared_rows=0
    cleared_values=0
    for rownum in range(2,ws.max_row+1):
        day=parse_excel_date(ws.cell(rownum,idx["Tarih"]+1).value)
        if day>=evaluation_from:
            home_xg_value=ws.cell(rownum,idx["Ev xG"]+1).value
            away_xg_value=ws.cell(rownum,idx["Dep xG"]+1).value
            if home_xg_value is not None or away_xg_value is not None:
                cleared_rows+=1
            cleared_values+=int(home_xg_value is not None)+int(away_xg_value is not None)
            ws.cell(rownum,idx["Ev xG"]+1).value=None
            ws.cell(rownum,idx["Dep xG"]+1).value=None

    team_counts=Counter()
    appended_by_league=Counter()
    for row in sorted(raw,key=lambda x:(x["date"],x["league"],x["home"],x["away"])):
        values=[None]*len(headers)
        values[idx["Lig"]]=row["league"]
        values[idx["Tarih"]]=row["date"]
        values[idx["Ev Sahibi"]]=row["home"]
        values[idx["Deplasman"]]=row["away"]
        values[idx["Ev Gol"]]=row["home_goals"]
        values[idx["Dep Gol"]]=row["away_goals"]
        values[idx["Ev xG"]]=row["home_xg"]
        values[idx["Dep xG"]]=row["away_xg"]
        if source_col is not None: values[source_col]="XGMind CC BY 4.0"
        if season_col is not None: values[season_col]="2025-26"
        ws.append(values)
        appended_by_league[row["league"]]+=1
        team_counts[(row["league"],normalize_name(aliases.get((row["league"],row["home"]),row["home"])))]+=1
        team_counts[(row["league"],normalize_name(aliases.get((row["league"],row["away"]),row["away"])))]+=1
    wb.save(output);wb.close()

    canonical_after=hashlib.sha256(workbook.read_bytes()).hexdigest()
    if canonical_before!=canonical_after:
        raise RuntimeError("Canonical workbook changed during XGMind QA preparation")
    teams_without_prior={}
    for league,teams in current_teams.items():
        covered={team for (lg,team),n in team_counts.items() if lg==league and n>=3}
        teams_without_prior[league]=sorted(teams-covered)
    manifest={
        "schema":"phase1-xgmind-prior-xg-qa-v1",
        "source_repository":"https://github.com/ddzyx/xgmind-football-xg-dataset",
        "source_git_commit":"ce718ae2d35190af89f4364026cd234de239ba35",
        "source_file":"data/european_football_xg_matches.csv",
        "source_license":"CC BY 4.0",
        "source_doi":"10.7910/DVN/IJ84J8",
        "upstream_provenance":"XGMind says compiled from publicly available sports statistics; underlying upstream providers are not itemized. Dataset-level CC BY 4.0 is documented; upstream chain remains a production-clearance caveat.",
        "source_csv_sha256":hashlib.sha256(history_csv.read_bytes()).hexdigest(),
        "evaluation_period":{"from":evaluation_from.isoformat(),"to":"2027-06-30"},
        "source_2025_26_counts":dict(all_source_counts),
        "historical_rows_appended":len(raw),
        "xgmind_source_aliases_added_to_qa_copy":aliases_added,
        "prior_history_scope":"Complete five-league XGMind 2025/26 cohort; all teams retained for unbiased league xG baselines.",
        "appended_by_league":dict(appended_by_league),
        "current_season_rows_with_any_xg_cleared":cleared_rows,
        "current_season_xg_values_cleared":cleared_values,
        "current_season_xg_used":False,
        "current_season_team_counts":{k:len(v) for k,v in current_teams.items()},
        "current_teams_without_three_prior_xg_matches":teams_without_prior,
        "prior_xg_model_scope":"XGMind 2025/26 match-level xG only; static pre-season prior for 2026/27 targets; no StrikerAPI/PitchAPI/11footy/OpenFootball xG mixed into this track.",
        "availability_rule":"2025/26 season ended before 2026/27 targets; current-season XGMind xG is deliberately excluded to avoid 30-day-lag point-in-time ambiguity.",
        "canonical_sha256_before":canonical_before,"canonical_sha256_after":canonical_after,
        "canonical_workbook_modified":False,
        "qa_copy_sha256":hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False))
    return manifest


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",required=True)
    p.add_argument("--history-csv",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--evaluation-from",default=EVALUATION_FROM.isoformat())
    a=p.parse_args()
    prepare(Path(a.workbook),Path(a.history_csv),Path(a.out),date.fromisoformat(a.evaluation_from))


if __name__=="__main__":
    main()
