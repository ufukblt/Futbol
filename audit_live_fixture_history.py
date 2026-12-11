#!/usr/bin/env python3
"""Audit live fixture history readiness using canonical plus checksum-verified Form-only supplements."""
from __future__ import annotations
import argparse, hashlib, json
from datetime import date, datetime, timezone
from pathlib import Path
from offline_model_engine import load_matches, normalize_name
from supplemental_results import load_supplemental_results

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"

def as_day(value):
    if isinstance(value, datetime): return value.date()
    if isinstance(value, date): return value
    return date.fromisoformat(str(value)[:10])

def as_utc(value):
    return datetime.fromisoformat(str(value).replace("Z","+00:00")).astimezone(timezone.utc)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def assess_fixture_history(rows, league, home_key, away_key, kickoff, minimum=10, max_age_days=14):
    cutoff=as_day(kickoff)
    prior=[r for r in rows if r["league"]==league and r["date"]<cutoff]
    def team_rows(key):
        return sorted([r for r in prior if
            r.get("home_key",normalize_name(r["home"]))==key or
            r.get("away_key",normalize_name(r["away"]))==key], key=lambda r:r["date"])
    home=team_rows(home_key); away=team_rows(away_key)
    hlast=home[-1]["date"] if home else None
    alast=away[-1]["date"] if away else None
    hage=(cutoff-hlast).days if hlast else None
    aage=(cutoff-alast).days if alast else None
    enough=len(home)>=minimum and len(away)>=minimum
    fresh=(hage is not None and aage is not None and hage<=max_age_days and aage<=max_age_days)
    form_ready=enough and fresh
    def xg_complete(team):
        window=team[-5:]
        return len(window)==5 and all(r.get("hxg") is not None and r.get("axg") is not None for r in window)
    hx=xg_complete(home); ax=xg_complete(away)
    xg_ready=form_ready and hx and ax
    return {
      "home_prior_matches":len(home),"away_prior_matches":len(away),
      "home_last_prior_match":hlast.isoformat() if hlast else None,
      "away_last_prior_match":alast.isoformat() if alast else None,
      "home_history_age_days":hage,"away_history_age_days":aage,
      "form_ready":form_ready,"home_last5_xg_complete":hx,"away_last5_xg_complete":ax,
      "xg_ready":xg_ready,"harman50_ready":form_ready and xg_ready,
      "status":"READY_FORM_XG_HARMAN50" if xg_ready else ("READY_FORM_ONLY" if form_ready else
        ("STALE_TEAM_HISTORY" if enough and not fresh else "INSUFFICIENT_HISTORY"))
    }

def build_report(workbook, reconciliation_path, espn_path, open_manifest_path, now=None):
    now=now or datetime.now(timezone.utc)
    rec= json.loads(Path(reconciliation_path).read_text(encoding="utf-8"))
    espn=json.loads(Path(espn_path).read_text(encoding="utf-8"))
    op= json.loads(Path(open_manifest_path).read_text(encoding="utf-8"))
    for label,obj in (("ESPN",espn),("OPEN_MATCHDAY",op),("RECONCILIATION",rec)):
        stamp=obj.get("created_at_utc")
        if not stamp: return {"status":"BLOCKED","reason":f"MISSING_{label}_TIMESTAMP","records":[]}
        age=(now-as_utc(stamp)).total_seconds()
        if age < -300 or age > 12*3600:
            return {"status":"BLOCKED","reason":f"INVALID_OR_STALE_{label}_SNAPSHOT","records":[]}
    if rec.get("espn_retrieved_at_utc")!=espn.get("created_at_utc") or rec.get("open_matchday_retrieved_at_utc")!=op.get("created_at_utc"):
        return {"status":"BLOCKED","reason":"RECONCILIATION_SNAPSHOT_MISMATCH","records":[]}
    rows=load_matches(workbook)
    supplemental=load_supplemental_results(workbook,open_manifest_path,rows,now=now)
    if supplemental.get("status")!="OK":
        return {"status":"BLOCKED","reason":"SUPPLEMENTAL_RESULTS_"+str(supplemental.get("reason") or supplemental.get("status")),
                "supplemental_counts":supplemental.get("counts",{}),"records":[]}
    rows.extend(supplemental["records"])
    rows.sort(key=lambda r:(r["date"],r["league"],r["home"],r["away"]))
    events={str(e.get("event_id")):e for e in espn.get("events",[]) if e.get("event_id")}
    records=[]
    for f in rec.get("records",[]):
        if f.get("status")!="MATCHED" or not f.get("espn_event_id"): continue
        e=events.get(str(f["espn_event_id"]))
        if not e or e.get("status_state")!="pre" or e.get("completed") is True or not e.get("kickoff_utc"): continue
        kickoff=as_utc(e["kickoff_utc"])
        if kickoff<=now: continue
        league=f["league"]; home=f["open_home"]; away=f["open_away"]
        aliases={}
        for r in rows:
            aliases[(r["league"],r["home"])]=r.get("home_key",normalize_name(r["home"]))
            aliases[(r["league"],r["away"])]=r.get("away_key",normalize_name(r["away"]))
        hk=aliases.get((league,home),normalize_name(home)); ak=aliases.get((league,away),normalize_name(away))
        quality=assess_fixture_history(rows,league,hk,ak,kickoff.date())
        records.append({"league":league,"kickoff_utc":kickoff.isoformat(),"home":home,"away":away,
          "event_id":str(e["event_id"]),"team_history":quality})
    counts={}
    for r in records:
        s=r["team_history"]["status"]; counts[s]=counts.get(s,0)+1
    return {"schema":"live-fixture-history-readiness-v1","status":"OK","created_at_utc":now.isoformat(),
      "canonical_workbook_sha256":sha(workbook),"reconciliation_sha256":sha(reconciliation_path),
      "espn_snapshot_sha256":sha(espn_path),"open_matchday_manifest_sha256":sha(open_manifest_path),
      "supplemental_results":supplemental.get("counts",{}),"supplemental_policy":"FORM_ONLY_XG_NULL",
      "minimum_prior_matches_per_team":10,"maximum_history_age_days":14,
      "counts":counts,"fixture_count":len(records),"records":records,
      "policy":"Strictly pre-kickoff match history; source checksum and explicit team aliases required; missing xG remains null; this is readiness only, not a forecast."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    p.add_argument("--reconciliation",default=str(ROOT/"reconciliation_reports"/"latest.json"))
    p.add_argument("--espn",default=str(ROOT/"espn_snapshots"/"latest.json"))
    p.add_argument("--open-manifest",default=str(ROOT/"data_snapshots"/"latest.json"))
    p.add_argument("--json-out")
    a=p.parse_args()
    result=build_report(a.workbook,a.reconciliation,a.espn,a.open_manifest)
    rendered=json.dumps(result,ensure_ascii=False,indent=2); print(rendered)
    if a.json_out:
        out=Path(a.json_out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(rendered+"\\n",encoding="utf-8")
    return 0 if result.get("status")=="OK" else 2
if __name__=="__main__": raise SystemExit(main())
