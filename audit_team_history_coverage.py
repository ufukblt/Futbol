#!/usr/bin/env python3
"""Audit pre-fixture team-history coverage; never backfills or invents matches."""
from __future__ import annotations
import argparse, json, unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
FIXTURE_SHEET="22_Kasim_Fikstur"
HISTORY_SHEET="Takim_Mac_Gecmisi"

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or ""))
    return "".join(c.lower() for c in s if c.isalnum())

def as_date(v):
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    return date.fromisoformat(str(v)[:10])

def audit(path, minimum=10):
    wb=load_workbook(path,read_only=True,data_only=True)
    for s in (FIXTURE_SHEET,HISTORY_SHEET):
        if s not in wb.sheetnames: raise ValueError(f"Required sheet missing: {s}")
    fws=wb[FIXTURE_SHEET]; fit=fws.iter_rows(values_only=True); fh=next(fit)
    fi={str(x).strip():i for i,x in enumerate(fh)}
    hws=wb[HISTORY_SHEET]; hit=hws.iter_rows(values_only=True); hh=next(hit)
    hi={str(x).strip():i for i,x in enumerate(hh)}
    fcols=("Lig","Tarih","Ev Sahibi","Deplasman")
    hcols=("Lig","Tarih","Takım","Saha","Takım xG","Rakip xG")
    if any(x not in fi for x in fcols) or any(x not in hi for x in hcols):
        raise ValueError("Required coverage columns missing")
    fixtures=[r for r in fit if r and r[fi["Lig"]] is not None]
    history=[r for r in hit if r and r[hi["Lig"]] is not None]
    records=[]
    for f in fixtures:
        league=str(f[fi["Lig"]]); cutoff=as_date(f[fi["Tarih"]])
        for team,venue in ((str(f[fi["Ev Sahibi"]]),"Ev"),(str(f[fi["Deplasman"]]),"Dep")):
            matches=[]
            for r in history:
                if str(r[hi["Lig"]])!=league or norm(r[hi["Takım"]])!=norm(team): continue
                if r[hi["Tarih"]] is None or as_date(r[hi["Tarih"]])>=cutoff: continue
                matches.append(r)
            matches.sort(key=lambda r:as_date(r[hi["Tarih"]]))
            last=matches[-minimum:]
            valid_xg=sum(r[hi["Takım xG"]] is not None and r[hi["Rakip xG"]] is not None for r in last)
            records.append({"league":league,"fixture_date":cutoff.isoformat(),"team":team,"fixture_venue":venue,
                "prior_match_count":len(matches),"required_matches":minimum,
                "last_prior_match":as_date(matches[-1][hi["Tarih"]]).isoformat() if matches else None,
                "last_window_xg_complete":valid_xg==len(last) and len(last)>=minimum,
                "last_window_xg_rows":valid_xg,
                "status":"PASS" if len(matches)>=minimum and valid_xg>=minimum else "INSUFFICIENT_HISTORY_OR_XG"})
    wb.close()
    counts=Counter(x["status"] for x in records)
    return {"schema":"team-history-coverage-audit-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),
      "workbook":Path(path).name,"fixture_sheet":FIXTURE_SHEET,"history_sheet":HISTORY_SHEET,
      "minimum_prior_matches":minimum,"team_fixture_rows":len(records),"counts":dict(counts),
      "policy":"Strictly before fixture date; no future results, no synthetic rows, no inferred xG.",
      "records":records}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--workbook",default=str(DEFAULT)); p.add_argument("--minimum",type=int,default=10); p.add_argument("--json-out")
    a=p.parse_args(); report=audit(a.workbook,a.minimum); s=json.dumps(report,ensure_ascii=False,indent=2); print(s)
    if a.json_out:
        out=Path(a.json_out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(s+"\n",encoding="utf-8")
if __name__=="__main__": main()
