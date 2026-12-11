"""Strict competition filter for XG Mind rows using canonical Open-Matchday team rosters.

XG Mind's generic league labels can contain same-named competitions from other countries.
Rows are admitted only when both clubs belong to the configured target-league roster.
"""
from __future__ import annotations
import csv
from pathlib import Path

def norm(value: str) -> str:
    return " ".join(str(value).casefold().strip().split())

def load_rosters(path: Path) -> dict[str, set[str]]:
    rosters={}
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            league=row["league"].strip()
            rosters.setdefault(league,set()).update((norm(row["home"]),norm(row["away"])))
    return rosters

def load_aliases(path: Path) -> dict[tuple[str,str],str]:
    aliases={}
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            key=(row["league"].strip(),norm(row["xgmind_team"]))
            value=norm(row["canonical_team"])
            if key in aliases and aliases[key]!=value:
                raise ValueError(f"Conflicting alias: {key}")
            aliases[key]=value
    return aliases

def classify_xgmind_rows(rows, rosters, aliases=None, season_year="2026"):
    aliases=aliases or {}
    accepted=[]; rejected=[]
    for row in rows:
        league=str(row.get("league","")).strip()
        if str(row.get("season_year","")) != str(season_year):
            rejected.append({"match_id":row.get("match_id"),"league":league,"home_team":row.get("home_team"),"away_team":row.get("away_team"),"reason":"OUTSIDE_CANONICAL_SEASON_ROSTER","season_year":row.get("season_year")})
            continue
        roster=rosters.get(league,set())
        home_raw=norm(row.get("home_team","")); away_raw=norm(row.get("away_team",""))
        home=aliases.get((league,home_raw),home_raw); away=aliases.get((league,away_raw),away_raw)
        if home in roster and away in roster:
            accepted.append(row)
        else:
            rejected.append({"match_id":row.get("match_id"),"league":league,
                             "home_team":row.get("home_team"),"away_team":row.get("away_team"),
                             "reason":"TEAM_NOT_IN_CANONICAL_TARGET_ROSTER"})
    return accepted,rejected

def main():
    import argparse,json,hashlib
    ap=argparse.ArgumentParser()
    ap.add_argument("--xgmind",required=True)
    ap.add_argument("--rosters",required=True)
    ap.add_argument("--aliases",required=True)
    ap.add_argument("--out",required=True)
    ap.add_argument("--season-year",default="2026")
    a=ap.parse_args()
    roster=load_rosters(Path(a.rosters)); aliases=load_aliases(Path(a.aliases))
    with Path(a.xgmind).open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    accepted,rejected=classify_xgmind_rows(rows,roster,aliases,season_year=a.season_year)
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(accepted)
    report={"source_file":Path(a.xgmind).name,"source_sha256":hashlib.sha256(Path(a.xgmind).read_bytes()).hexdigest(),
            "roster_file":Path(a.rosters).name,"accepted":len(accepted),"rejected":len(rejected),
            "rejected_reason_counts":{"TEAM_NOT_IN_CANONICAL_TARGET_ROSTER":len(rejected)},
            "competition_scope":"Both home and away teams must match the canonical league-specific roster.",
            "canonical_season_year":str(a.season_year),
            "outside_season_rows":sum(1 for x in rejected if x["reason"]=="OUTSIDE_CANONICAL_SEASON_ROSTER"),
            "rejected_target_by_reason":{reason:sum(1 for x in rejected if x["reason"]==reason and x["league"] in roster) for reason in ("OUTSIDE_CANONICAL_SEASON_ROSTER","TEAM_NOT_IN_CANONICAL_TARGET_ROSTER")},
            "xg_policy":"No imputation; original xG fields preserved.",
            "alias_count":len(aliases),
            "accepted_by_target_league":{league:sum(1 for x in accepted if x["league"]==league) for league in sorted(roster)},
            "rejected_by_target_league":{league:sum(1 for x in rejected if x["league"]==league) for league in sorted(roster)},
            "accepted_latest_by_target_league":{league:max((x["match_date"] for x in accepted if x["league"]==league),default=None) for league in sorted(roster)},
            "rejected_target_sample_by_league":{league:[x for x in rejected if x["league"]==league and x["reason"]=="TEAM_NOT_IN_CANONICAL_TARGET_ROSTER"][:30] for league in sorted(roster)},
            "outside_season_sample":[x for x in rejected if x["reason"]=="OUTSIDE_CANONICAL_SEASON_ROSTER"][:30],
            "accepted_target_sample":[{k:x.get(k) for k in ("match_id","match_date","season_year","league","home_team","away_team","xg_home","xg_away")} for x in accepted if x["league"] in roster][-100:],
            "rejected_sample":rejected[:100]}
    out.with_suffix(".qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
