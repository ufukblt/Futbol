#!/usr/bin/env python3
"""Read-only structural audit of the canonical 529-match workbook."""
from __future__ import annotations
import argparse, hashlib, json, math, unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

REQUIRED_SHEETS={"Mac_Duzeyi","Takim_Adi_Denetimi","Mac_Butunlugu_Kontrol"}
REQUIRED_COLUMNS=("Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG")
OPTIONAL_STATS=("Ev Şut","Dep Şut","Ev İsabetli Şut","Dep İsabetli Şut")
EXPECTED_TEAMS={"Premier League":20,"La Liga":20,"Bundesliga":18,"Serie A":20,"Ligue 1":18}

def norm(value):
    s=unicodedata.normalize("NFKD",str(value or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.casefold().strip().split())

def as_date(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    return date.fromisoformat(str(value)[:10])

def valid_nonnegative(value,integer=False):
    if isinstance(value,bool): return False
    try: x=float(value)
    except (TypeError,ValueError): return False
    return math.isfinite(x) and x>=0 and (not integer or x.is_integer())

def audit_workbook(path):
    path=Path(path)
    if not path.is_file(): raise FileNotFoundError(path)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        missing=sorted(REQUIRED_SHEETS-set(wb.sheetnames))
        if missing: raise ValueError(f"Required sheets missing: {missing}")
        ws=wb["Mac_Duzeyi"]; it=ws.iter_rows(values_only=True); header=next(it,None)
        if not header: raise ValueError("Mac_Duzeyi is empty")
        ix={str(v).strip():i for i,v in enumerate(header) if v is not None}
        absent=[x for x in REQUIRED_COLUMNS if x not in ix]
        if absent: raise ValueError(f"Required match columns missing: {absent}")
        aws=wb["Takim_Adi_Denetimi"]; ai_it=aws.iter_rows(values_only=True); ah=next(ai_it,None)
        aix={str(v).strip():i for i,v in enumerate(ah or []) if v is not None}
        if any(x not in aix for x in ("Lig","Kaynak takım adı","Standart eşleşme anahtarı")):
            raise ValueError("Alias sheet schema invalid")
        aliases=defaultdict(set)
        for r in ai_it:
            if all(r[aix[x]] is not None for x in ("Lig","Kaynak takım adı","Standart eşleşme anahtarı")):
                aliases[(str(r[aix["Lig"]]).strip(),norm(r[aix["Kaynak takım adı"]]))].add(norm(r[aix["Standart eşleşme anahtarı"]]))
        conflicts=[{"league":k[0],"source_team":k[1],"canonical_values":sorted(v)} for k,v in aliases.items() if len(v)>1]
        amap={k:next(iter(v)) for k,v in aliases.items() if len(v)==1}
        counts=Counter(); missing_fields=Counter(); optional_missing=Counter(); keys=Counter()
        teams=defaultdict(set); dates=[]; invalid=[]; xg_bad=0; source_missing=0
        for n,r in enumerate(it,start=2):
            if not r or all(v is None for v in r): continue
            if r[ix["Lig"]] is None:
                invalid.append({"row":n,"reason":"blank_league"}); continue
            league=str(r[ix["Lig"]]).strip(); home=str(r[ix["Ev Sahibi"]] or "").strip(); away=str(r[ix["Deplasman"]] or "").strip()
            vals={k:(r[i] if i<len(r) else None) for k,i in ix.items()}
            for col in REQUIRED_COLUMNS:
                if vals[col] is None or (isinstance(vals[col],str) and not vals[col].strip()): missing_fields[col]+=1
            try: d=as_date(vals["Tarih"]); dates.append(d)
            except Exception:
                d=None; invalid.append({"row":n,"reason":"invalid_date"})
            if not all(valid_nonnegative(vals[x],True) for x in ("Ev Gol","Dep Gol")):
                invalid.append({"row":n,"reason":"invalid_score"})
            if not all(valid_nonnegative(vals[x]) for x in ("Ev xG","Dep xG")):
                xg_bad+=1; invalid.append({"row":n,"reason":"missing_or_invalid_xg"})
            hk=amap.get((league,norm(home))); ak=amap.get((league,norm(away)))
            if not hk: invalid.append({"row":n,"reason":"unmapped_home_team","team":home})
            if not ak: invalid.append({"row":n,"reason":"unmapped_away_team","team":away})
            if hk and ak:
                if hk==ak: invalid.append({"row":n,"reason":"same_canonical_home_away"})
                teams[league].update((hk,ak))
                if d: keys[(league,d.isoformat(),hk,ak)]+=1
            if "Kaynak" in ix and not str(vals.get("Kaynak") or "").strip(): source_missing+=1
            for col in OPTIONAL_STATS:
                if col in ix and vals.get(col) is None: optional_missing[col]+=1
            counts[league]+=1
        duplicates=[{"league":k[0],"date":k[1],"home_key":k[2],"away_key":k[3],"rows":v} for k,v in keys.items() if v>1]
        cw=wb["Mac_Butunlugu_Kontrol"]; control=list(cw.iter_rows(min_row=2,values_only=True))
        status=Counter(str(r[4]).strip() for r in control if len(r)>4 and r[4] is not None)
        league_summary={}
        for lg in sorted(set(counts)|set(EXPECTED_TEAMS)):
            seen=len(teams[lg]); expected=EXPECTED_TEAMS.get(lg)
            league_summary[lg]={"matches":counts[lg],"canonical_teams_seen":seen,"expected_teams":expected,
                                "team_count_matches_expected":seen==expected if expected else None}
        return {"schema":"canonical-workbook-integrity-audit-v1","generated_at_utc":datetime.now(timezone.utc).isoformat(),
          "workbook_name":path.name,"workbook_sha256":digest,"read_only":True,"sheets_count":len(wb.sheetnames),
          "match_rows":sum(counts.values()),"unique_canonical_fixture_keys":len(keys),"duplicate_fixture_keys":duplicates,
          "date_min":min(dates).isoformat() if dates else None,"date_max":max(dates).isoformat() if dates else None,
          "missing_required_fields":dict(missing_fields),"invalid_row_count":len(invalid),"invalid_rows":invalid,
          "xg_missing_or_invalid_match_pairs":xg_bad,"source_missing_rows":source_missing,
          "optional_stat_missing_rows":dict(optional_missing),"alias_source_keys":len(aliases),
          "alias_conflict_count":len(conflicts),"alias_conflicts":conflicts,
          "unmapped_team_rows":sum(x["reason"].startswith("unmapped_") for x in invalid),
          "league_summary":league_summary,"match_completeness_control_rows":len(control),
          "match_completeness_control_status":dict(status),
          "limitations":["Internal structural consistency only; no independent provider-truth verification.",
                         "Optional statistics remain missing and are never imputed.","The source workbook is never modified."]}
    finally: wb.close()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--workbook",required=True); p.add_argument("--out",default="canonical_workbook_audit.json")
    a=p.parse_args(); report=audit_workbook(a.workbook)
    Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"matches":report["match_rows"],"unique_keys":report["unique_canonical_fixture_keys"],
      "duplicates":len(report["duplicate_fixture_keys"]),"invalid_rows":report["invalid_row_count"],
      "unmapped_team_rows":report["unmapped_team_rows"],"xg_bad":report["xg_missing_or_invalid_match_pairs"],"output":a.out},ensure_ascii=False))
if __name__=="__main__": main()
