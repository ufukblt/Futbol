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

def classify_xgmind_rows(rows, rosters):
    accepted=[]; rejected=[]
    for row in rows:
        league=str(row.get("league","")).strip()
        roster=rosters.get(league,set())
        home=norm(row.get("home_team","")); away=norm(row.get("away_team",""))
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
    ap.add_argument("--out",required=True)
    a=ap.parse_args()
    roster=load_rosters(Path(a.rosters))
    with Path(a.xgmind).open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    accepted,rejected=classify_xgmind_rows(rows,roster)
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(accepted)
    report={"source_file":Path(a.xgmind).name,"source_sha256":hashlib.sha256(Path(a.xgmind).read_bytes()).hexdigest(),
            "roster_file":Path(a.rosters).name,"accepted":len(accepted),"rejected":len(rejected),
            "rejected_reason_counts":{"TEAM_NOT_IN_CANONICAL_TARGET_ROSTER":len(rejected)},
            "competition_scope":"Both home and away teams must match the canonical league-specific roster.",
            "xg_policy":"No imputation; original xG fields preserved.",
            "rejected_sample":rejected[:100]}
    out.with_suffix(".qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
