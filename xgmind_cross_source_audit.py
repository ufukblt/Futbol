#!/usr/bin/env python3
"""Independent XG Mind vs canonical xG source agreement audit.
Research-only: never changes canonical xG, forecast features, or historical locks.
Only exact normalized team aliases that resolve uniquely inside the canonical league are accepted.
"""
from __future__ import annotations
import argparse, csv, hashlib, io, json, math, statistics, unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from offline_model_engine import load_matches

DATA_URL_TEMPLATE="https://raw.githubusercontent.com/ddzyx/xgmind-football-xg-dataset/{commit}/data/european_football_xg_matches.csv"
API_URL="https://api.github.com/repos/ddzyx/xgmind-football-xg-dataset/commits/main"
TARGET={"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}
REQUIRED={"match_date","league","home_team","away_team","home_score","away_score","xg_home","xg_away"}

def norm(value):
    s=unicodedata.normalize("NFKD",str(value or ""))
    return "".join(c.lower() for c in s if c.isalnum() and not unicodedata.combining(c))

def fetch(url):
    req=Request(url,headers={"User-Agent":"FutbolModel-XGMind-Audit/1.0","Accept":"application/vnd.github+json"})
    with urlopen(req,timeout=45) as response:
        if response.status!=200: raise RuntimeError(f"HTTP {response.status}: {url}")
        return response.read()

def workbook_aliases(path):
    from openpyxl import load_workbook
    wb=load_workbook(path,read_only=True,data_only=True)
    if "Mac_Duzeyi" not in wb.sheetnames or "Takim_Adi_Denetimi" not in wb.sheetnames:
        wb.close(); raise ValueError("Canonical workbook missing required sheets")
    ws=wb["Takim_Adi_Denetimi"]; it=ws.iter_rows(values_only=True); header=next(it)
    ix={str(v).strip():i for i,v in enumerate(header) if v is not None}
    needed=("Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak")
    if any(v not in ix for v in needed):
        wb.close(); raise ValueError("Team crosswalk columns missing")
    alias_candidates={}
    for row in it:
        league=row[ix["Lig"]]; source=row[ix["Kaynak takım adı"]]; key=row[ix["Standart eşleşme anahtarı"]]
        if league is None or source is None or key is None: continue
        if row[ix["Kaynak"]] not in ("Open Matchday","xGTables/Sportmonks"): continue
        alias_candidates.setdefault((str(league),norm(source)),set()).add(str(key))
    rows=load_matches(path)
    known={}
    for row in rows:
        for side in ("home","away"):
            key=row["home_key"] if side=="home" else row["away_key"]
            known.setdefault(row["league"],set()).add(key)
            raw=row[side]
            alias_candidates.setdefault((row["league"],norm(raw)),set()).add(key)
    aliases={}
    ambiguous=[]
    for k,values in alias_candidates.items():
        valid={v for v in values if v in known.get(k[0],set())}
        if len(valid)==1: aliases[k]=next(iter(valid))
        elif len(valid)>1: ambiguous.append({"league":k[0],"normalized_source_team":k[1],"candidate_keys":sorted(valid)})
    wb.close()
    ambiguous_keys={(x["league"],x["normalized_source_team"]) for x in ambiguous}
    return aliases,known,ambiguous,ambiguous_keys,rows

def audit_dataset(workbook,csv_bytes,retrieved_at=None,source_commit=None):
    retrieved_at=retrieved_at or datetime.now(timezone.utc)
    digest=hashlib.sha256(csv_bytes).hexdigest()
    text=csv_bytes.decode("utf-8-sig")
    reader=csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
        raise ValueError("XG Mind CSV schema missing required fields")
    aliases,known,ambiguous_aliases,ambiguous_keys,canonical=workbook_aliases(workbook)
    canonical_by_key={}
    for r in canonical:
        k=(r["league"],r["date"].isoformat(),r["home_key"],r["away_key"])
        if k in canonical_by_key:
            raise ValueError(f"Canonical archive contains duplicate fixture key: {k}")
        canonical_by_key[k]=r
    counts={"raw_rows":0,"target_league_rows":0,"exact_team_pair_mapped":0,
            "unmapped_or_foreign_team_rows":0,"ambiguous_team_rows":0,"duplicate_xgmind_keys":0,
            "score_matched":0,"score_conflicts":0,"canonical_match_not_found":0,"invalid_rows":0}
    xg_diffs={"home":[],"away":[]}
    by_league={}
    seen=set()
    dates=[]
    for row in reader:
        counts["raw_rows"]+=1
        league=row.get("league","")
        if league not in TARGET: continue
        counts["target_league_rows"]+=1
        try:
            d=datetime.fromisoformat(row["match_date"][:10]).date()
            if d>retrieved_at.date(): raise ValueError("future match date")
            hg=int(row["home_score"]); ag=int(row["away_score"])
            xh=float(row["xg_home"]); xa=float(row["xg_away"])
            if hg<0 or ag<0 or not all(math.isfinite(v) and 0<=v<=8 for v in (xh,xa)):
                raise ValueError("invalid score or xG")
        except Exception:
            counts["invalid_rows"]+=1; continue
        home_alias=(league,norm(row["home_team"])); away_alias=(league,norm(row["away_team"]))
        hk=aliases.get(home_alias); ak=aliases.get(away_alias)
        if home_alias in ambiguous_keys or away_alias in ambiguous_keys:
            counts["ambiguous_team_rows"]+=1; continue
        if not hk or not ak:
            counts["unmapped_or_foreign_team_rows"]+=1; continue
        counts["exact_team_pair_mapped"]+=1
        key=(league,d.isoformat(),hk,ak)
        if key in seen:
            counts["duplicate_xgmind_keys"]+=1; continue
        seen.add(key); dates.append(d)
        canonical_row=canonical_by_key.get(key)
        if canonical_row is None:
            counts["canonical_match_not_found"]+=1; continue
        if int(canonical_row["hg"])!=hg or int(canonical_row["ag"])!=ag:
            counts["score_conflicts"]+=1; continue
        counts["score_matched"]+=1
        for side,xg,base in (("home",xh,canonical_row["hxg"]),("away",xa,canonical_row["axg"])):
            if base is None: continue
            xg_diffs[side].append((xg-float(base)))
            q=by_league.setdefault(league,{"score_matched":0,"home_abs_diff":[],"away_abs_diff":[]})
            q[f"{side}_abs_diff"].append(abs(xg-float(base)))
        by_league.setdefault(league,{"score_matched":0,"home_abs_diff":[],"away_abs_diff":[]})["score_matched"]+=1
    def mean_abs(values): return round(sum(abs(x) for x in values)/len(values),4) if values else None
    def mean_signed(values): return round(statistics.mean(values),4) if values else None
    league_summary={}
    for league,q in by_league.items():
        league_summary[league]={"score_matched":q["score_matched"],
            "home_xg_mae_vs_canonical":round(statistics.mean(q["home_abs_diff"]),4) if q["home_abs_diff"] else None,
            "away_xg_mae_vs_canonical":round(statistics.mean(q["away_abs_diff"]),4) if q["away_abs_diff"] else None}
    latest=max(dates).isoformat() if dates else None
    lag_days=(retrieved_at.date()-max(dates)).days if dates else None
    return {"schema":"xgmind-independent-xg-source-audit-v1","status":"RESEARCH_ONLY",
      "retrieved_at_utc":retrieved_at.isoformat(),"source_commit":source_commit,
      "source_url":DATA_URL_TEMPLATE,"source_license":"CC BY 4.0; attribution required",
      "source_sha256":digest,"counts":counts,"latest_mapped_source_match_date":latest,
      "lag_days_from_retrieval":lag_days,"ambiguous_crosswalk_entries":ambiguous_aliases,
      "overall":{"home_xg_mae_vs_canonical":mean_abs(xg_diffs["home"]),
                 "away_xg_mae_vs_canonical":mean_abs(xg_diffs["away"]),
                 "home_xg_signed_bias":mean_signed(xg_diffs["home"]),
                 "away_xg_signed_bias":mean_signed(xg_diffs["away"])},
      "by_league":league_summary,
      "policy":"Exact normalized aliases only; league-scoped canonical team allowlist; foreign-league contamination rejected when teams are not in canonical league; score conflicts excluded from xG comparison; no model input replacement or forecast promotion."}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default="data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx")
    ap.add_argument("--out",default="xgmind_audits/latest.json")
    args=ap.parse_args()
    now=datetime.now(timezone.utc)
    commit=json.loads(fetch(API_URL).decode("utf-8"))
    commit_sha=commit.get("sha")
    if not commit_sha: raise RuntimeError("XG Mind source commit SHA missing")
    pinned_url=DATA_URL_TEMPLATE.format(commit=commit_sha)
    raw=fetch(pinned_url)
    report=audit_dataset(args.workbook,raw,now,commit_sha)
    report["source_url"]=pinned_url
    report["source_commit_date_utc"]=commit.get("commit",{}).get("committer",{}).get("date")
    out=Path(args.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":report["status"],"counts":report["counts"],"latest":report["latest_mapped_source_match_date"],"sha256":report["source_sha256"]},ensure_ascii=False))
if __name__=="__main__": main()
