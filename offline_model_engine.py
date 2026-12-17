#!/usr/bin/env python3
"""Offline, chronological Form / xG / Harman50 engine for the canonical workbook.
Does not call live APIs, modify the source workbook, or retrofit frozen forecasts.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
OUT=ROOT/"offline_outputs"
WINDOW=5
MIN_HISTORY=3
MIN_LAMBDA=0.15
MAX_LAMBDA=4.0
MAX_GOALS=10

def parse_day(v):
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    return date.fromisoformat(str(v)[:10])

def num(v):
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError): return None

def normalize_name(value):
    return " ".join(str(value).strip().lower().split())

def load_matches(path):
    wb=load_workbook(path,read_only=True,data_only=True)
    if "Mac_Duzeyi" not in wb.sheetnames: raise ValueError("Mac_Duzeyi sheet missing")
    aliases={}
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        aws=wb["Takim_Adi_Denetimi"]
        av=list(aws.iter_rows(values_only=True))
        if av:
            ai={str(h).strip():i for i,h in enumerate(av[0])}
            needed=("Lig","Kaynak takım adı","Standart eşleşme anahtarı")
            if all(x in ai for x in needed):
                for ar in av[1:]:
                    if ar[ai["Lig"]] is not None and ar[ai["Kaynak takım adı"]] is not None and ar[ai["Standart eşleşme anahtarı"]] is not None:
                        aliases[(str(ar[ai["Lig"]]),str(ar[ai["Kaynak takım adı"]]))]=str(ar[ai["Standart eşleşme anahtarı"]])
    ws=wb["Mac_Duzeyi"]
    rows=ws.iter_rows(values_only=True)
    headers=next(rows)
    idx={str(h).strip():i for i,h in enumerate(headers)}
    required=["Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG"]
    missing=[x for x in required if x not in idx]
    if missing: raise ValueError(f"Missing columns: {missing}")
    data=[]
    for r in rows:
        if not r or r[idx["Lig"]] is None: continue
        hg=num(r[idx["Ev Gol"]]); ag=num(r[idx["Dep Gol"]])
        if hg is None or ag is None: continue
        league=str(r[idx["Lig"]]); home=str(r[idx["Ev Sahibi"]]); away=str(r[idx["Deplasman"]])
        data.append({"league":league,"date":parse_day(r[idx["Tarih"]]),
          "home":home,"away":away,
          "home_key":aliases.get((league,home),normalize_name(home)),
          "away_key":aliases.get((league,away),normalize_name(away)),
          "hg":hg,"ag":ag,"hxg":num(r[idx["Ev xG"]]),"axg":num(r[idx["Dep xG"]])})
    wb.close()
    return sorted(data,key=lambda x:(x["date"],x["league"],x["home"],x["away"]))

def load_pitchapi_history(path):
    """Load only PitchAPI match results and shot-xG; never blend another xG provider."""
    payload=json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema")!="pitchapi-match-team-xg-v1":
        raise ValueError("Unsupported provider-history schema")
    rows=[]; skipped_score=0; skipped_xg=0; skipped_hash=0; skipped_timestamp=0
    for m in payload.get("matches",[]):
        if m.get("xg_complete") is not True or num(m.get("home_xg")) is None or num(m.get("away_xg")) is None:
            skipped_xg+=1; continue
        if m.get("score_complete") is not True or num(m.get("home_goals")) is None or num(m.get("away_goals")) is None:
            skipped_score+=1; continue
        hashes=(m.get("shot_payload_sha256"),m.get("match_payload_sha256"))
        if not all(isinstance(h,str) and len(h)==64 and all(ch in "0123456789abcdef" for ch in h.lower()) for h in hashes):
            skipped_hash+=1; continue
        if parse_utc_timestamp(m.get("observed_at_utc")) is None:
            skipped_timestamp+=1; continue
        home=str(m.get("home_team") or "").strip(); away=str(m.get("away_team") or "").strip()
        league=str(m.get("league") or "").strip()
        if not home or not away or not league: continue
        rows.append({
          "league":league,"date":parse_day(m.get("date")),"home":home,"away":away,
          "home_key":normalize_name(home),"away_key":normalize_name(away),
          "hg":int(m["home_goals"]),"ag":int(m["away_goals"]),
          "hxg":float(m["home_xg"]),"axg":float(m["away_xg"]),
          "npxg_complete":bool(m.get("npxg_complete")),
          "home_npxg":num(m.get("home_npxg")),"away_npxg":num(m.get("away_npxg")),
          "form_source":"pitchapi_match_summary","xg_source":"pitchapi_shot_expected_goals",
          "provider_match_id":m.get("match_id"),
          "observed_at_utc":m.get("observed_at_utc"),
          "source_snapshot_sha256":m.get("shot_payload_sha256"),
          "match_snapshot_sha256":m.get("match_payload_sha256")
        })
    rows.sort(key=lambda x:(x["date"],x["league"],x["home"],x["away"]))
    return rows,{"provider":"pitchapi_only","rows_read":len(payload.get("matches",[])),
                 "usable_rows":len(rows),"skipped_missing_score":skipped_score,
                 "skipped_missing_xg":skipped_xg,"skipped_invalid_hash":skipped_hash,
                 "skipped_invalid_observed_at":skipped_timestamp,
                 "source_window":payload.get("source_window"),
                 "npxg_complete_rows":sum(1 for r in rows if r.get("npxg_complete") is True),
                 "xg_source":"pitchapi_shot_expected_goals",
                 "normalized_history_file_sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def parse_utc_timestamp(value):
    if not isinstance(value,str) or not value.strip():
        return None
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        if parsed.tzinfo is None: return None
        return parsed.astimezone(timezone.utc)
    except Exception:
        return None

def filter_provider_history_asof(history,league,kickoff_utc,input_cutoff_utc):
    """Keep only provider observations demonstrably available before this fixture's cutoff."""
    cutoff=parse_utc_timestamp(input_cutoff_utc)
    kickoff=parse_utc_timestamp(kickoff_utc)
    if cutoff is None or kickoff is None:
        return [],{"status":"MISSING_OR_INVALID_CUTOFF_OR_KICKOFF","rows_input":len(history),"rows_eligible":0}
    if cutoff>=kickoff:
        return [],{"status":"CUTOFF_NOT_BEFORE_KICKOFF","rows_input":len(history),"rows_eligible":0}
    eligible=[]; excluded_date=0; excluded_observation=0
    for row in history:
        if row.get("league")!=league: continue
        if row.get("date") is None or row["date"]>=kickoff.date():
            excluded_date+=1; continue
        observed=parse_utc_timestamp(row.get("observed_at_utc"))
        if observed is None or observed>cutoff:
            excluded_observation+=1; continue
        eligible.append(row)
    eligible.sort(key=lambda x:(x["date"],x.get("home",""),x.get("away","")))
    return eligible,{"status":"ASOF_FILTERED","input_cutoff_utc":cutoff.isoformat(),
      "kickoff_utc":kickoff.isoformat(),"rows_input":len(history),"rows_eligible":len(eligible),
      "rows_excluded_same_or_future_day":excluded_date,
      "rows_excluded_missing_or_late_observation":excluded_observation}

def history_provenance(history,league,home,away):
    """Hash and identify the last-five records per side that can influence this fixture."""
    chosen={}
    for team in (home,away):
        team_rows=[r for r in history if r.get("league")==league and
                   (r.get("home_key",r.get("home"))==team or r.get("away_key",r.get("away"))==team)]
        for row in team_rows[-WINDOW:]:
            key=row.get("provider_match_id") or (row.get("date"),row.get("home"),row.get("away"))
            chosen[str(key)]=row
    rows=list(chosen.values())
    league_rows=[r for r in history if r.get("league")==league]
    league_hashes=sorted({h for row in league_rows for h in (row.get("source_snapshot_sha256"),row.get("match_snapshot_sha256"))
                          if isinstance(h,str) and len(h)==64 and all(ch in "0123456789abcdef" for ch in h.lower())})
    league_manifest=hashlib.sha256("|".join(league_hashes).encode()).hexdigest() if league_hashes else None
    hashes=sorted({h for row in rows for h in (row.get("source_snapshot_sha256"),row.get("match_snapshot_sha256"))
                   if isinstance(h,str) and len(h)==64 and all(ch in "0123456789abcdef" for ch in h.lower())})
    observed=[parse_utc_timestamp(row.get("observed_at_utc")) for row in rows]
    observed=[x for x in observed if x is not None]
    return {"history_matches_used":len(rows),"league_history_match_count":len(league_rows),
      "league_history_source_hash_manifest_sha256":league_manifest,
      "provider_match_ids":sorted(str(r.get("provider_match_id")) for r in rows if r.get("provider_match_id")),
      "source_snapshot_sha256s":hashes,
      "latest_observed_at_utc":max(observed).isoformat() if observed else None}

def poisson(lam,k):
    return math.exp(-lam)*lam**k/math.factorial(k)

def score_distribution(lh,la):
    p=[]
    for h in range(MAX_GOALS+1):
        for a in range(MAX_GOALS+1):
            p.append((h,a,poisson(lh,h)*poisson(la,a)))
    z=sum(x[2] for x in p)
    return [(h,a,v/z) for h,a,v in p]

def summarize(lh,la):
    dist=score_distribution(lh,la)
    home=sum(p for h,a,p in dist if h>a)
    draw=sum(p for h,a,p in dist if h==a)
    away=max(0.0,1-home-draw)
    best=max(dist,key=lambda x:x[2])
    top3=sorted(dist,key=lambda x:x[2],reverse=True)[:3]
    return {"lambda_home":round(lh,4),"lambda_away":round(la,4),
      "p_home":round(home,6),"p_draw":round(draw,6),"p_away":round(away,6),
      "score":f"{best[0]}-{best[1]}","score_probability":round(best[2],6),
      "top3":[{"score":f"{h}-{a}","p":round(p,6)} for h,a,p in top3]}

def means(rows, team, venue, kind):
    selected=[r for r in rows if r.get("home_key",r["home"])==team or r.get("away_key",r["away"])==team]
    selected=selected[-WINDOW:]
    if not selected: return None
    if kind=="form":
        scored=[r["hg"] if r.get("home_key",r["home"])==team else r["ag"] for r in selected]
        conceded=[r["ag"] if r.get("home_key",r["home"])==team else r["hg"] for r in selected]
    else:
        scored=[r["hxg"] if r.get("home_key",r["home"])==team else r["axg"] for r in selected]
        conceded=[r["axg"] if r.get("home_key",r["home"])==team else r["hxg"] for r in selected]
        if any(x is None for x in scored+conceded): return None
    return sum(scored)/len(scored),sum(conceded)/len(conceded),len(selected)

def league_baselines(history,kind):
    if kind=="form":
        h=[r["hg"] for r in history]; a=[r["ag"] for r in history]
    else:
        pairs=[(r["hxg"],r["axg"]) for r in history if r["hxg"] is not None and r["axg"] is not None]
        h=[x[0] for x in pairs]; a=[x[1] for x in pairs]
    if not h or not a: return None
    return sum(h)/len(h),sum(a)/len(a),((sum(h)+sum(a))/(len(h)+len(a)))

def team_history_freshness(history,league,home,away,fixture_date,max_age_days=14):
    """Return each side's latest strictly-prior match date and age; missing/stale history blocks READY."""
    if isinstance(max_age_days,bool) or not isinstance(max_age_days,int) or max_age_days<0:
        raise ValueError("max_age_days must be a non-negative integer")
    target=parse_day(fixture_date)
    result={}
    for side,team in (("home",home),("away",away)):
        dates=[r["date"] for r in history if r["league"]==league and
               (r.get("home_key",r["home"])==team or r.get("away_key",r["away"])==team) and
               r["date"]<target]
        last=max(dates) if dates else None
        age=(target-last).days if last else None
        result[side]={"last_match_date":last.isoformat() if last else None,"age_days":age}
    fresh=all(result[s]["age_days"] is not None and result[s]["age_days"]<=max_age_days for s in ("home","away"))
    return {"fresh":fresh,"max_age_days":max_age_days,**result}

def predict(history,league,home,away,kind):
    hist=[r for r in history if r["league"]==league]
    base=league_baselines(hist,kind)
    if not base: return None
    hmean=means(hist,home,"home",kind); amean=means(hist,away,"away",kind)
    if not hmean or not amean or hmean[2]<MIN_HISTORY or amean[2]<MIN_HISTORY: return None
    # Last-five team attack × opponent defensive concession, scaled by the matching league venue average.
    lh=min(MAX_LAMBDA,max(MIN_LAMBDA,(hmean[0]*amean[1]/base[0]))) if base[0] else None
    la=min(MAX_LAMBDA,max(MIN_LAMBDA,(amean[0]*hmean[1]/base[1]))) if base[1] else None
    if lh is None or la is None or not all(math.isfinite(x) and x>=0.0 for x in (lh,la)): return None
    return summarize(lh,la)

def brier(probs,actual):
    y=[1.0 if i==actual else 0.0 for i in range(3)]
    return sum((p-t)**2 for p,t in zip(probs,y))

def outcome(h,a): return 0 if h>a else (1 if h==a else 2)

def evaluate(rows,xg_history_cutoff=None):
    """Evaluate Form and xG separately; optional cutoff freezes xG history at a pre-season date."""
    cutoff=parse_day(xg_history_cutoff) if xg_history_cutoff is not None else None
    models=("form","xg","harman50")
    scored={m:[] for m in models}
    for i,target in enumerate(rows):
        # Exclude same-day matches to prevent leakage.
        hist=[r for r in rows[:i] if r["date"]<target["date"]]
        pf=predict(hist,target["league"],target.get("home_key",normalize_name(target["home"])),target.get("away_key",normalize_name(target["away"])),"form")
        xg_hist=[r for r in hist if cutoff is None or r["date"]<cutoff]
        px=predict(xg_hist,target["league"],target.get("home_key",normalize_name(target["home"])),target.get("away_key",normalize_name(target["away"])),"xg")
        preds={"form":pf,"xg":px}
        if pf and px:
            preds["harman50"]=summarize((pf["lambda_home"]+px["lambda_home"])/2,
                                       (pf["lambda_away"]+px["lambda_away"])/2)
        actual=outcome(target["hg"],target["ag"])
        for m,p in preds.items():
            if not p: continue
            probs=[p["p_home"],p["p_draw"],p["p_away"]]
            ll=-math.log(max(probs[actual],1e-12))
            actual_score=f'{int(target["hg"])}-{int(target["ag"])}'
            exact=(p["score"]==actual_score)
            sh,sa=map(int,p["score"].split("-"))
            top3_hit=actual_score in {x["score"] for x in p["top3"]}
            scored[m].append({"date":target["date"].isoformat(),"league":target["league"],
              "home":target["home"],"away":target["away"],"actual_score":actual_score,
              "log_loss":ll,"brier":brier(probs,actual),"correct_1x2":max(range(3),key=probs.__getitem__)==actual,
              "p_home":probs[0],"p_draw":probs[1],"p_away":probs[2],"actual_outcome":actual,
              "exact":exact,"top3_hit":top3_hit,"top1_score_probability":p["score_probability"],
              "within1":abs(sh-target["hg"])<=1 and abs(sa-target["ag"])<=1})
    summary={}
    for m,arr in scored.items():
        n=len(arr)
        summary[m]={"matches":n,"log_loss":round(sum(x["log_loss"] for x in arr)/n,6) if n else None,
          "brier":round(sum(x["brier"] for x in arr)/n,6) if n else None,
          "accuracy_1x2_pct":round(100*sum(x["correct_1x2"] for x in arr)/n,2) if n else None,
          "exact_pct":round(100*sum(x["exact"] for x in arr)/n,2) if n else None,
          "top3_exact_pct":round(100*sum(x["top3_hit"] for x in arr)/n,2) if n else None,
          "mean_top1_score_probability":round(sum(x["top1_score_probability"] for x in arr)/n,6) if n else None,
          "within1_pct":round(100*sum(x["within1"] for x in arr)/n,2) if n else None}
    return summary,scored


def load_provider_team_strength(path):
    if not path: return {}
    payload=json.loads(Path(path).read_text(encoding="utf-8"))
    schema=payload.get("schema")
    if schema not in ("strikerapi-team-strength-input-v1","pitchapi-team-strength-input-v1"):
        raise ValueError("Unsupported provider team-strength schema")
    source_default="pitchapi_team_last5" if schema=="pitchapi-team-strength-input-v1" else "strikerapi_team_last5"
    # Current StrikerAPI team aggregates can include cup matches; reject until league-only scope is proven.
    if payload.get("competition_scope")!="league_only":
        return {}
    out={}
    for row in payload.get("team_strength",[]):
        required=("league","team","venue","observed_at_utc","source_snapshot_sha256")
        if not all(row.get(k) for k in required): continue
        if row.get("competition_scope")!="league_only": continue
        if row["venue"] not in ("home","away"): continue
        try:
            observed=datetime.fromisoformat(row["observed_at_utc"].replace("Z","+00:00"))
            if observed.tzinfo is None: continue
            xf=num(row.get("xg_for")); xa=num(row.get("xg_against"))
            games=num(row.get("games"))
        except Exception: continue
        if xf is None or xa is None or xf<0 or xa<0 or games is None or games<MIN_HISTORY: continue
        digest=str(row["source_snapshot_sha256"])
        if len(digest)!=64 or any(ch not in "0123456789abcdef" for ch in digest.lower()): continue
        if not row.get("team_id"): continue
        key=(str(row["league"]),normalize_name(row["team"]),row["venue"])
        if key in out: raise ValueError(f"duplicate provider team-strength key: {key}")
        out[key]={**row,"xg_for":xf,"xg_against":xa,"games":games,"observed":observed,
                   "source":row.get("source") or source_default}
    return out

def predict_xg_provider(history,league,home,away,provider,input_cutoff_utc,kickoff_utc):
    # Provider snapshots must have existed by the forecast's declared input cutoff.
    cutoff=datetime.fromisoformat(input_cutoff_utc.replace("Z","+00:00")) if isinstance(input_cutoff_utc,str) else input_cutoff_utc
    kickoff=datetime.fromisoformat(kickoff_utc.replace("Z","+00:00")) if isinstance(kickoff_utc,str) else kickoff_utc
    if cutoff.tzinfo is None or kickoff.tzinfo is None or cutoff>=kickoff: return None
    hist=[r for r in history if r["league"]==league and r["date"]<kickoff.date()]
    base=league_baselines(hist,"xg")
    if not base or not base[0] or not base[1]: return None
    h=provider.get((league,normalize_name(home),"home"))
    a=provider.get((league,normalize_name(away),"away"))
    if not h or not a: return None
    for row in (h,a):
        age=(cutoff-row["observed"]).total_seconds()/3600
        if age<0 or age>168: return None
    lh=min(MAX_LAMBDA,max(MIN_LAMBDA,h["xg_for"]*a["xg_against"]/base[0]))
    la=min(MAX_LAMBDA,max(MIN_LAMBDA,a["xg_for"]*h["xg_against"]/base[1]))
    result=summarize(lh,la)
    result["input_source"]=h.get("source","strikerapi_team_last5")
    result["source_snapshot_ids"]=[h["source_snapshot_sha256"],a["source_snapshot_sha256"]]
    result["observed_at_utc"]=[h["observed_at_utc"],a["observed_at_utc"]]
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--fixtures",help="CSV with league,date,home,away columns for offline prediction")
    ap.add_argument("--provider-team-strength",help="Sanitized StrikerAPI or PitchAPI model_inputs.json; exact team/league/venue keys only, max age 168h")
    ap.add_argument("--provider-history",help="Normalized provider match JSON; when set, Form and xG baselines use only that provider history")
    ap.add_argument("--max-history-age-days",type=int,default=14,help="Maximum age of each team latest prior match for READY status (default: 14)")
    args=ap.parse_args()
    provider_history_audit=None
    if args.provider_history:
        rows,provider_history_audit=load_pitchapi_history(Path(args.provider_history))
    else:
        rows=load_matches(Path(args.workbook))
    provider_supplied=bool(args.provider_team_strength)
    provider_strength=load_provider_team_strength(args.provider_team_strength)
    OUT.mkdir(exist_ok=True)
    if args.provider_history:
        metrics={"status":"NOT_EVALUATED_NO_HISTORICAL_POINT_IN_TIME_CAPTURE","matches":0}
        detail={m:[] for m in ("form","xg","harman50")}
    else:
        metrics,detail=evaluate(rows)
    report={"schema":"offline-form-xg-harman50-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),
      "history_source_type":"pitchapi_only" if args.provider_history else "canonical_workbook",
      "source_history_file":Path(args.provider_history).name if args.provider_history else Path(args.workbook).name,
      "workbook_xg_provenance":None if args.provider_history else "Sportmonks xGTables v1 CSV; rights unverified; legacy private-only track",
      "provider_history_audit":provider_history_audit,"historical_matches":len(rows),
      "chronology":"Only strictly earlier dates are used; same-day matches are excluded.",
      "backtest_validity":"NOT_POINT_IN_TIME_VERIFIED_FOR_PROVIDER_HISTORY" if args.provider_history else "RETROSPECTIVE_WORKBOOK_ONLY_NOT_A_PROSPECTIVE_LOCK_TEST",
      "competition_scope":"Predictions require prior history in the exact league/competition label; no cross-competition fallback is allowed.",
      "window_last_n_matches":WINDOW,"minimum_team_history_all_venues":MIN_HISTORY,
      "models":{"form":"Last-five completed matches (all venues) goals for/against, scaled by league home/away goal baselines; independent Poisson.",
        "xg":"Last-five completed matches (all venues) xG/xGA, scaled by league home/away xG baselines; independent Poisson; missing xG blocks this model.",
        "harman50":"Arithmetic 50/50 mean of Form and xG expected goals; independent Poisson."},
      "backtest":metrics,"promotion_status":"RESEARCH_ONLY; no prospective lock evidence; do not promote automatically."}
    (OUT/"offline_backtest_summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    for m,arr in detail.items():
        with (OUT/f"backtest_{m}.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=["date","league","home","away","actual_score","log_loss","brier","correct_1x2","p_home","p_draw","p_away","actual_outcome","exact","top3_hit","top1_score_probability","within1"]); w.writeheader(); w.writerows(arr)
    if args.fixtures:
        forecasts=[]
        alias_lookup={}
        for r in rows:
            alias_lookup[(r["league"],r["home"])]=r.get("home_key",normalize_name(r["home"]))
            alias_lookup[(r["league"],r["away"])]=r.get("away_key",normalize_name(r["away"]))
        with open(args.fixtures,encoding="utf-8-sig",newline="") as f:
            for q in csv.DictReader(f):
                try: d=parse_day(q["date"])
                except Exception: continue
                cutoff=q.get("input_cutoff_utc","").strip()
                kickoff=q.get("kickoff_utc","").strip()
                hk=alias_lookup.get((q["league"],q["home"]),normalize_name(q["home"]))
                ak=alias_lookup.get((q["league"],q["away"]),normalize_name(q["away"]))
                if args.provider_history:
                    hist,asof_audit=filter_provider_history_asof(rows,q["league"],kickoff,cutoff)
                else:
                    hist=[r for r in rows if r["date"]<d]
                    asof_audit={"status":"NOT_APPLICABLE_CANONICAL_WORKBOOK"}
                freshness=team_history_freshness(hist,q["league"],hk,ak,d,args.max_history_age_days)
                pf=predict(hist,q["league"],hk,ak,"form")
                px=predict_xg_provider(hist,q["league"],q["home"],q["away"],provider_strength,cutoff,kickoff) if provider_supplied and cutoff and kickoff else None
                if px is None and args.provider_history and not provider_supplied:
                    px=predict(hist,q["league"],hk,ak,"xg")
                if px is None and not args.provider_history and not provider_supplied:
                    px=predict(hist,q["league"],hk,ak,"xg")
                ph=summarize((pf["lambda_home"]+px["lambda_home"])/2,(pf["lambda_away"]+px["lambda_away"])/2) if pf and px else None
                data_status=("STALE_TEAM_HISTORY" if not freshness["fresh"] else ("READY" if pf and px else ("FORM_ONLY" if pf else "PARTIAL_OR_INSUFFICIENT_HISTORY")))
                provenance=history_provenance(hist,q["league"],hk,ak) if args.provider_history else {"status":"SOURCE_HASHES_NOT_AVAILABLE_IN_WORKBOOK"}
                if args.provider_history:
                    provenance["normalized_history_file_sha256"]=provider_history_audit.get("normalized_history_file_sha256")
                if args.provider_history and provider_supplied:
                    provider_xg_status="ELIGIBLE" if px and px.get("input_source")=="pitchapi_team_last5" else "PITCHAPI_TEAM_FEATURES_MISSING_OR_BLOCKED"
                elif args.provider_history:
                    provider_xg_status="PITCHAPI_HISTORY_ASOF_ELIGIBLE" if px else "PITCHAPI_HISTORY_ASOF_BLOCKED_OR_INSUFFICIENT"
                elif provider_supplied:
                    provider_xg_status="ELIGIBLE" if px and px.get("input_source") else ("MISSING_CUTOFF_OR_KICKOFF" if not cutoff or not kickoff else "UNMATCHED_STALE_OR_SCOPE_BLOCKED")
                else:
                    provider_xg_status="HISTORICAL_WORKBOOK_NOT_PIT_VERIFIED" if px else "NOT_SUPPLIED"
                forecasts.append({"date":d.isoformat(),"league":q["league"],"home":q["home"],"away":q["away"],
                  "fixture_id":q.get("fixture_id"),"source_event_id":q.get("espn_event_id"),
                  "home_team_id":q.get("home_team_id"),"away_team_id":q.get("away_team_id"),
                  "fixture_reconciliation_sha256":q.get("fixture_reconciliation_sha256"),
                  "input_cutoff_utc":cutoff or None,"kickoff_utc":kickoff or None,
                  "history_freshness":freshness,"asof_filter":asof_audit,"history_provenance":provenance,
                  "form":pf,"xg":px,"harman50":ph,"data_status":data_status,
                  "provider_xg_status":provider_xg_status,
                  "xg_source":px.get("input_source") if px and px.get("input_source") else ("pitchapi_shot_expected_goals" if px and args.provider_history else ("historical_workbook_unverified_pit" if px else None))})
        (OUT/"offline_forecasts_draft.json").write_text(json.dumps({"schema":"draft-not-locked","forecasts":forecasts},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"historical_matches":len(rows),"backtest":metrics},ensure_ascii=False))
if __name__=="__main__": main()
