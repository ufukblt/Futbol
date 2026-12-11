#!/usr/bin/env python3
"""Research-only venue-split xG challenger. Never changes core model or locks."""
from __future__ import annotations
import argparse, csv, json, math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
OUT=ROOT/"venue_challenger_outputs"
WINDOW=5
MIN_HISTORY=3
SHRINK_PRIOR=3
MAX_GOALS=10

def day(v):
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    return date.fromisoformat(str(v)[:10])

def number(v):
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError): return None

def load(path):
    wb=load_workbook(path,read_only=True,data_only=True)
    if "Mac_Duzeyi" not in wb.sheetnames: raise ValueError("Mac_Duzeyi sheet missing")
    ws=wb["Mac_Duzeyi"]; it=ws.iter_rows(values_only=True); headers=next(it)
    ix={str(x).strip():i for i,x in enumerate(headers)}
    required=("Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG")
    missing=[x for x in required if x not in ix]
    if missing: raise ValueError(f"Missing columns: {missing}")
    aliases={}
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        rows=list(wb["Takim_Adi_Denetimi"].iter_rows(values_only=True))
        if rows:
            ai={str(x).strip():i for i,x in enumerate(rows[0])}
            for r in rows[1:]:
                try: aliases[(str(r[ai["Lig"]]),str(r[ai["Kaynak takım adı"]]))]=str(r[ai["Standart eşleşme anahtarı"]])
                except (KeyError,TypeError,IndexError): pass
    data=[]
    for r in it:
        if not r or r[ix["Lig"]] is None: continue
        vals={k:r[ix[k]] for k in required}
        if any(vals[k] is None for k in ("Ev Gol","Dep Gol","Ev xG","Dep xG")): continue
        league=str(vals["Lig"]); home=str(vals["Ev Sahibi"]); away=str(vals["Deplasman"])
        data.append({"date":day(vals["Tarih"]),"league":league,"home":home,"away":away,
          "hk":aliases.get((league,home),home.strip().lower()),"ak":aliases.get((league,away),away.strip().lower()),
          "hg":int(float(vals["Ev Gol"])),"ag":int(float(vals["Dep Gol"])),
          "hxg":float(vals["Ev xG"]),"axg":float(vals["Dep xG"])})
    wb.close()
    return sorted(data,key=lambda x:(x["date"],x["league"],x["home"],x["away"]))

def recent(records,venue=None):
    rows=[r for r in records if venue is None or r["venue"]==venue]
    if not rows: rows=records
    rows=rows[-WINDOW:]
    return (sum(r["for"] for r in rows)/len(rows),
            sum(r["against"] for r in rows)/len(rows),len(rows))

def blend(venue_rates,overall_rates):
    vf,va,n=venue_rates; of,oa,_=overall_rates
    weight=n/(n+SHRINK_PRIOR)
    return weight*vf+(1-weight)*of,weight*va+(1-weight)*oa

def poisson(lam,k): return math.exp(-lam)*lam**k/math.factorial(k)

def forecast(lh,la):
    cells=[(h,a,poisson(lh,h)*poisson(la,a)) for h in range(MAX_GOALS+1) for a in range(MAX_GOALS+1)]
    total=sum(x[2] for x in cells); cells=[(h,a,p/total) for h,a,p in cells]
    probs=[sum(p for h,a,p in cells if h>a),sum(p for h,a,p in cells if h==a),sum(p for h,a,p in cells if h<a)]
    ranked=sorted(cells,key=lambda x:x[2],reverse=True)
    return {"lh":lh,"la":la,"probs":probs,"score":ranked[0][:2],"top3":[x[:2] for x in ranked[:3]]}

def evaluate(rows):
    team=defaultdict(list); scored={"all_venue":[],"venue_split":[]}
    # Predictions for a whole date are made before any match on that date is added.
    dates=sorted({r["date"] for r in rows})
    for d in dates:
        todays=[r for r in rows if r["date"]==d]
        for target in todays:
            hist=[r for r in rows if r["league"]==target["league"] and r["date"]<d]
            if len(hist)<MIN_HISTORY: continue
            lh0=sum(r["hxg"] for r in hist)/len(hist)
            la0=sum(r["axg"] for r in hist)/len(hist)
            hrec=team[(target["league"],target["hk"])]
            arec=team[(target["league"],target["ak"])]
            if len(hrec)<MIN_HISTORY or len(arec)<MIN_HISTORY or lh0<=0 or la0<=0: continue
            ho=recent(hrec); ao=recent(arec)
            hv=recent(hrec,"home"); av=recent(arec,"away")
            # Baseline: recent xG/xGA across all venues.
            base_h=ho[0]*ao[1]/lh0; base_a=ao[0]*ho[1]/la0
            # Challenger: venue-specific rates, shrunk toward all-venue form.
            hvf,hva=blend(hv,ho); avf,ava=blend(av,ao)
            split_h=hvf*ava/lh0; split_a=avf*hva/la0
            for model,xh,xa in (("all_venue",base_h,base_a),("venue_split",split_h,split_a)):
                xh=min(4.0,max(.15,xh)); xa=min(4.0,max(.15,xa))
                f=forecast(xh,xa); actual=(target["hg"],target["ag"])
                outcome=0 if actual[0]>actual[1] else (1 if actual[0]==actual[1] else 2)
                chosen=max(range(3),key=lambda i:f["probs"][i])
                brier=sum((p-(1 if i==outcome else 0))**2 for i,p in enumerate(f["probs"]))
                sc=f["score"]
                scored[model].append({"date":d.isoformat(),"league":target["league"],"home":target["home"],"away":target["away"],
                  "actual":f'{actual[0]}-{actual[1]}',"predicted":f'{sc[0]}-{sc[1]}',
                  "log_loss":-math.log(max(f["probs"][outcome],1e-12)),"brier":brier,
                  "correct_1x2":chosen==outcome,"exact":sc==actual,
                  "top3":actual in f["top3"],"goal_mae":(abs(xh-actual[0])+abs(xa-actual[1]))/2})
        for r in todays:
            team[(r["league"],r["hk"])].append({"for":r["hxg"],"against":r["axg"],"venue":"home"})
            team[(r["league"],r["ak"])].append({"for":r["axg"],"against":r["hxg"],"venue":"away"})
    summary={}
    for model,items in scored.items():
        n=len(items)
        summary[model]={"matches":n,
          "log_loss":round(sum(x["log_loss"] for x in items)/n,6) if n else None,
          "brier":round(sum(x["brier"] for x in items)/n,6) if n else None,
          "accuracy_1x2_pct":round(100*sum(x["correct_1x2"] for x in items)/n,2) if n else None,
          "exact_score_pct":round(100*sum(x["exact"] for x in items)/n,2) if n else None,
          "top3_score_pct":round(100*sum(x["top3"] for x in items)/n,2) if n else None,
          "goal_mae":round(sum(x["goal_mae"] for x in items)/n,6) if n else None}
    return summary,scored

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT))
    args=ap.parse_args()
    rows=load(args.workbook); summary,detail=evaluate(rows)
    OUT.mkdir(exist_ok=True)
    report={"schema":"venue-split-xg-challenger-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),
      "source_workbook":Path(args.workbook).name,"matches_loaded":len(rows),
      "method":"Strictly prior dates only; same-day fixtures scored before any same-day results are appended; team last-five xG/xGA; venue-specific rates shrunk toward all-venue rates with 3-match prior.",
      "comparison_sample":"Identical eligible matches for both arms; minimum 3 prior team matches; xG missing rows excluded.",
      "metrics":summary,"status":"RESEARCH_ONLY_NOT_PROMOTED"}
    (OUT/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    for model,items in detail.items():
        with (OUT/f"{model}.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=list(items[0]) if items else ["date","league","home","away"]); w.writeheader(); w.writerows(items)
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
