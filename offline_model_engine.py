#!/usr/bin/env python3
"""Offline, chronological Form / xG / Harman50 engine for the canonical workbook.
Does not call live APIs, modify the source workbook, or retrofit frozen forecasts.
"""
from __future__ import annotations
import argparse, csv, json, math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook
from build_xgmind_bootstrap_priors import load_bootstrap as load_xgmind_bootstrap, predict_xgmind_bootstrap

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
OUT=ROOT/"offline_outputs"
WINDOW=5
MIN_HISTORY=3
MIN_PROVIDER_XG_GAMES=5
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

def evaluate(rows):
    models=("form","xg","harman50")
    scored={m:[] for m in models}
    for i,target in enumerate(rows):
        # Exclude same-day matches to prevent leakage.
        hist=[r for r in rows[:i] if r["date"]<target["date"]]
        pf=predict(hist,target["league"],target.get("home_key",normalize_name(target["home"])),target.get("away_key",normalize_name(target["away"])),"form")
        px=predict(hist,target["league"],target.get("home_key",normalize_name(target["home"])),target.get("away_key",normalize_name(target["away"])),"xg")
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
    if payload.get("schema")!="strikerapi-team-strength-input-v1":
        raise ValueError("Unsupported provider team-strength schema")
    # Provider PIT xG is a five-match input: reject partial 3/4-match samples even though the general engine permits 3 historical rows.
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
        if xf is None or xa is None or xf<0 or xa<0 or games is None or games<MIN_PROVIDER_XG_GAMES: continue
        digest=str(row["source_snapshot_sha256"])
        if len(digest)!=64 or any(ch not in "0123456789abcdef" for ch in digest.lower()): continue
        if not row.get("team_id"): continue
        key=(str(row["league"]),normalize_name(row["team"]),row["venue"])
        if key in out: raise ValueError(f"duplicate provider team-strength key: {key}")
        out[key]={**row,"xg_for":xf,"xg_against":xa,"games":games,"observed":observed}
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
    result["input_source"]="strikerapi_team_last5"
    result["source_snapshot_ids"]=[h["source_snapshot_sha256"],a["source_snapshot_sha256"]]
    result["observed_at_utc"]=[h["observed_at_utc"],a["observed_at_utc"]]
    return result


def load_xgmind_live_priors(priors_path, manifest_path):
    """Load only a hash-matched, schema-complete XG Mind lagged-prior artifact."""
    manifest=json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("schema")!="xgmind-lagged-xg-snapshot-v1" or manifest.get("source")!="xgmind_public_archive":
        raise ValueError("Unsupported XG Mind live-prior manifest")
    if manifest.get("license")!="CC BY 4.0" or manifest.get("lag_policy_status")!="EXPECTED_30_DAY_LAG":
        raise ValueError("XG Mind live-prior licence or archive-lag gate failed")
    digest=str(manifest.get("source_sha256",""))
    if len(digest)!=64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
        raise ValueError("XG Mind live-prior source SHA-256 is invalid")
    retrieved=datetime.fromisoformat(str(manifest.get("retrieved_at_utc","")).replace("Z","+00:00"))
    if retrieved.tzinfo is None or retrieved.utcoffset() is None:
        raise ValueError("XG Mind live-prior retrieval timestamp must be timezone-aware")
    required={"fixture_id","kickoff_utc","league","xg_source","snapshot_retrieved_utc","source_sha256","eligibility",
              "home_prior_xg_for_avg10","home_prior_xg_against_avg10","away_prior_xg_for_avg10","away_prior_xg_against_avg10",
              "home_prior_valid_matches","away_prior_valid_matches","home_latest_xg_match_date","away_latest_xg_match_date",
              "home_xg_age_days","away_xg_age_days"}
    declared=set(manifest.get("prior_feature_columns",[]))
    if not required.issubset(declared):
        raise ValueError("XG Mind prior-feature manifest omits required feature columns")
    with open(priors_path,encoding="utf-8-sig",newline="") as handle:
        reader=csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("XG Mind prior-feature CSV schema is incomplete")
        rows=list(reader)
    if len(rows)!=int(manifest.get("fixture_count",-1)):
        raise ValueError("XG Mind prior-feature fixture count mismatch")
    eligible=sum(r.get("eligibility")=="ELIGIBLE_LAGGED_XG" for r in rows)
    if eligible!=int(manifest.get("prior_feature_numeric_rows",-1)) or eligible!=int(manifest.get("prior_feature_eligible_fixtures",-1)):
        raise ValueError("XG Mind prior-feature eligible row count mismatch")
    index={}
    for row in rows:
        key=row.get("fixture_id","")
        if not key or key in index:
            raise ValueError("XG Mind prior-feature fixture IDs must be unique and nonblank")
        if row.get("xg_source")!="xgmind_public_archive" or row.get("source_sha256")!=digest:
            raise ValueError("XG Mind prior-feature row source provenance mismatch")
        row_snapshot=datetime.fromisoformat(row["snapshot_retrieved_utc"].replace("Z","+00:00"))
        if row_snapshot.tzinfo is None or row_snapshot.utcoffset() is None or row_snapshot!=retrieved:
            raise ValueError("XG Mind prior-feature row snapshot timestamp mismatch")
        index[key]=row
    return index,manifest


def predict_xgmind_live_prior(fixture,prior_index,manifest,input_cutoff_utc,kickoff_utc,max_xg_age_days=45):
    """Use the exact fixture-keyed, source-pure live archive prior; never fuzzy join."""
    if not input_cutoff_utc or not kickoff_utc or not fixture.get("canonical_match_id"):
        return None
    try:
        cutoff=datetime.fromisoformat(input_cutoff_utc.replace("Z","+00:00"))
        kickoff=datetime.fromisoformat(kickoff_utc.replace("Z","+00:00"))
        retrieved=datetime.fromisoformat(manifest["retrieved_at_utc"].replace("Z","+00:00"))
    except (KeyError,TypeError,ValueError):
        return None
    if any(x.tzinfo is None or x.utcoffset() is None for x in (cutoff,kickoff,retrieved)):
        return None
    if cutoff>=kickoff or retrieved>cutoff:
        return None
    row=prior_index.get(str(fixture["canonical_match_id"]))
    if not row or row.get("eligibility")!="ELIGIBLE_LAGGED_XG":
        return None
    if row.get("league")!=fixture.get("league"):
        return None
    try:
        row_kickoff=datetime.fromisoformat(row["kickoff_utc"].replace("Z","+00:00"))
    except (KeyError,TypeError,ValueError):
        return None
    if row_kickoff.tzinfo is None or row_kickoff.utcoffset() is None or row_kickoff!=kickoff:
        return None
    for key in ("home_team_id","away_team_id"):
        if fixture.get(key) and row.get(key)!=fixture.get(key):
            return None
    if row.get("source_sha256")!=manifest.get("source_sha256"):
        return None
    values=manifest.get("by_league",{}).get(row["league"],{})
    base_home=num(values.get("avg_xg_home")); base_away=num(values.get("avg_xg_away"))
    h_for=num(row.get("home_prior_xg_for_avg10")); h_against=num(row.get("home_prior_xg_against_avg10"))
    a_for=num(row.get("away_prior_xg_for_avg10")); a_against=num(row.get("away_prior_xg_against_avg10"))
    h_n=num(row.get("home_prior_valid_matches")); a_n=num(row.get("away_prior_valid_matches"))
    h_age=num(row.get("home_xg_age_days")); a_age=num(row.get("away_xg_age_days"))
    if any(x is None for x in (base_home,base_away,h_for,h_against,a_for,a_against,h_n,a_n,h_age,a_age)):
        return None
    if base_home<=0 or base_away<=0 or min(h_for,h_against,a_for,a_against)<0:
        return None
    if (not float(h_n).is_integer() or not float(a_n).is_integer()
            or not float(h_age).is_integer() or not float(a_age).is_integer()
            or h_n<2 or a_n<2 or h_age<0 or a_age<0
            or h_age>max_xg_age_days or a_age>max_xg_age_days):
        return None
    try:
        h_last=date.fromisoformat(row["home_latest_xg_match_date"])
        a_last=date.fromisoformat(row["away_latest_xg_match_date"])
    except (KeyError,TypeError,ValueError):
        return None
    if (h_last>=kickoff.date() or a_last>=kickoff.date()
            or int(h_age)!=(kickoff.date()-h_last).days
            or int(a_age)!=(kickoff.date()-a_last).days):
        return None
    lh=min(MAX_LAMBDA,max(MIN_LAMBDA,h_for*a_against/base_home))
    la=min(MAX_LAMBDA,max(MIN_LAMBDA,a_for*h_against/base_away))
    return {
        "lambda_home":round(lh,6),"lambda_away":round(la,6),
        "input_source":"xgmind_public_archive_last10",
        "source_snapshot_ids":[manifest["source_sha256"]],
        "observed_at_utc":[manifest["retrieved_at_utc"]],
        "home_prior_valid_matches":int(h_n),"away_prior_valid_matches":int(a_n),
        "home_latest_xg_match_date":h_last.isoformat(),"away_latest_xg_match_date":a_last.isoformat(),
        "home_xg_age_days":int(h_age),"away_xg_age_days":int(a_age),
        "league_avg_xg_home":base_home,"league_avg_xg_away":base_away,
        "license":manifest["license"],
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--fixtures",help="CSV with league,date,home,away columns for offline prediction")
    ap.add_argument("--provider-team-strength",help="Sanitized StrikerAPI model_inputs.json; exact team/league/venue names only, max age 168h")
    ap.add_argument("--xgmind-bootstrap",help="CC BY 4.0 XG Mind 96-team bootstrap CSV; separate source-specific prospective xG model")
    ap.add_argument("--xgmind-live-priors",help="Hash-verified XG Mind lagged prior_features.csv from the free-source probe")
    ap.add_argument("--xgmind-live-manifest",help="Matching XG Mind live-prior manifest.json")
    ap.add_argument("--xgmind-manifest",default=str(ROOT/"data/xgmind/bootstrap_team_state_2026-12-04.manifest.json"))
    ap.add_argument("--xgmind-aliases",default=str(ROOT/"team_alias_registry_v64.json"))
    ap.add_argument("--max-xg-age-days",type=int,default=45,help="Maximum age of each XG Mind team's latest xG match (default: 45)")
    ap.add_argument("--max-history-age-days",type=int,default=14,help="Maximum age of each team latest prior match for READY status (default: 14)")
    args=ap.parse_args()
    rows=load_matches(Path(args.workbook))
    provider_supplied=bool(args.provider_team_strength)
    xgmind_bootstrap_supplied=bool(args.xgmind_bootstrap)
    xgmind_live_supplied=bool(args.xgmind_live_priors)
    xgmind_supplied=xgmind_bootstrap_supplied or xgmind_live_supplied
    if sum((provider_supplied,xgmind_bootstrap_supplied,xgmind_live_supplied))>1:
        raise ValueError("Choose exactly one xG source input; XG Mind archives and other providers are never blended.")
    if xgmind_live_supplied and not args.xgmind_live_manifest:
        raise ValueError("--xgmind-live-manifest is required with --xgmind-live-priors")
    provider_strength=load_provider_team_strength(args.provider_team_strength)
    if xgmind_bootstrap_supplied:
        xgmind_teams,xgmind_manifest=load_xgmind_bootstrap(
            args.xgmind_bootstrap,args.xgmind_manifest,args.xgmind_aliases
        )
        xgmind_registry=json.loads(Path(args.xgmind_aliases).read_text(encoding="utf-8"))
    else:
        xgmind_teams,xgmind_manifest,xgmind_registry=[],None,None
    if xgmind_live_supplied:
        xgmind_live_index,xgmind_live_manifest=load_xgmind_live_priors(
            args.xgmind_live_priors,args.xgmind_live_manifest
        )
    else:
        xgmind_live_index,xgmind_live_manifest={},None
    OUT.mkdir(exist_ok=True)
    metrics,detail=evaluate(rows)
    report={"schema":"offline-form-xg-harman50-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),
      "source_workbook":Path(args.workbook).name,"historical_matches":len(rows),
      "chronology":"Only strictly earlier dates are used; same-day matches are excluded.",
      "competition_scope":"Predictions require prior history in the exact league/competition label; no cross-competition fallback is allowed.",
      "window_last_n_matches":WINDOW,"minimum_team_history_all_venues":MIN_HISTORY,
      "models":{"form":"Last-five completed matches (all venues) goals for/against, scaled by league home/away goal baselines; independent Poisson.",
        "xg":("XG Mind current lagged-archive fixture-keyed last-10 xG-for/xG-against priors, scaled by same-snapshot league home/away xG baselines; source snapshot must predate the input cutoff; per-team latest xG age <=45 days; exact canonical fixture ID join; no provider blending." if xgmind_live_supplied else ("XG Mind 4 Dec last-10 bootstrap priors, scaled by its source-specific league home/away xG baselines; both snapshots must predate the input cutoff; per-team latest xG age <=45 days; no provider blending." if xgmind_bootstrap_supplied else ("Last-five completed matches (all venues) xG/xGA, scaled by league home/away xG baselines; independent Poisson; missing xG blocks this model." if not provider_supplied else "StrikerAPI timestamped team xG-for/xG-against input; source-pure and separately gated."))),
        "harman50":"Arithmetic 50/50 mean of Form and xG expected goals; independent Poisson; emitted only when both components and Form freshness are eligible."},
      "backtest":metrics,"backtest_xg_source":"historical_workbook_xgtables_sportmonks",
      "forecast_xg_source":"xgmind_public_archive_last10" if xgmind_live_supplied else ("xgmind_bootstrap_last10" if xgmind_bootstrap_supplied else ("strikerapi_team_last5" if provider_supplied else "historical_workbook")),
      "promotion_status":"RESEARCH_ONLY; no prospective lock evidence; do not promote automatically."}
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
                hist=[r for r in rows if r["date"]<d]
                hk=alias_lookup.get((q["league"],q["home"]),normalize_name(q["home"]))
                ak=alias_lookup.get((q["league"],q["away"]),normalize_name(q["away"]))
                freshness=team_history_freshness(hist,q["league"],hk,ak,d,args.max_history_age_days)
                pf=predict(hist,q["league"],hk,ak,"form")
                cutoff=q.get("input_cutoff_utc","").strip()
                kickoff=q.get("kickoff_utc","").strip()
                if xgmind_live_supplied and cutoff and kickoff:
                    xg_input=predict_xgmind_live_prior(q,xgmind_live_index,xgmind_live_manifest,cutoff,kickoff,args.max_xg_age_days)
                    px=summarize(xg_input["lambda_home"],xg_input["lambda_away"]) if xg_input else None
                    if px and xg_input:
                        px.update(xg_input)
                elif xgmind_bootstrap_supplied and cutoff and kickoff:
                    xg_input=predict_xgmind_bootstrap(q["league"],q["home"],q["away"],xgmind_teams,xgmind_manifest,xgmind_registry,cutoff,kickoff,args.max_xg_age_days)
                    px=summarize(xg_input["lambda_home"],xg_input["lambda_away"]) if xg_input else None
                    if px and xg_input:
                        px.update(xg_input)
                elif provider_supplied and cutoff and kickoff:
                    px=predict_xg_provider(hist,q["league"],q["home"],q["away"],provider_strength,cutoff,kickoff)
                elif not provider_supplied and not xgmind_supplied:
                    px=predict(hist,q["league"],hk,ak,"xg")
                ph=summarize((pf["lambda_home"]+px["lambda_home"])/2,(pf["lambda_away"]+px["lambda_away"])/2) if freshness["fresh"] and pf and px else None
                data_status=("STALE_TEAM_HISTORY" if not freshness["fresh"] else ("READY" if pf and px else "PARTIAL_OR_INSUFFICIENT_HISTORY"))
                if px and px.get("input_source")=="xgmind_public_archive_last10":
                    xg_status="ELIGIBLE_XGMIND_LIVE_ARCHIVE"
                elif px and px.get("input_source")=="xgmind_bootstrap_last10":
                    xg_status="ELIGIBLE_XGMIND_BOOTSTRAP"
                elif px and px.get("input_source"):
                    xg_status="ELIGIBLE_PROVIDER"
                elif (provider_supplied or xgmind_supplied) and (not cutoff or not kickoff):
                    xg_status="MISSING_CUTOFF_OR_KICKOFF"
                elif provider_supplied or xgmind_supplied:
                    xg_status="UNMATCHED_STALE_OR_SCOPE_BLOCKED"
                else:
                    xg_status="NOT_SUPPLIED" if px is None else "ELIGIBLE_HISTORICAL_WORKBOOK"
                forecasts.append({"date":d.isoformat(),"league":q["league"],"home":q["home"],"away":q["away"],
                  "history_freshness":freshness,"form":pf,"xg":px,"harman50":ph,"data_status":data_status,"provider_xg_status":xg_status,"xg_source":px.get("input_source") if px and px.get("input_source") else ("historical_workbook" if px else None)})
        (OUT/"offline_forecasts_draft.json").write_text(json.dumps({"schema":"draft-not-locked","forecasts":forecasts},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"historical_matches":len(rows),"backtest":metrics},ensure_ascii=False))
if __name__=="__main__": main()
