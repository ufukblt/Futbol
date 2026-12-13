#!/usr/bin/env python3
"""Read-only consistency audit between canonical workbook and V26 audit workbook.
This is NOT parity evidence for the GitHub offline engine.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from openpyxl import load_workbook

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def date_key(v):
    if isinstance(v,datetime): return v.date().isoformat()
    if isinstance(v,date): return v.isoformat()
    return str(v).strip()[:10]

def read_index(path,sheet):
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        it=wb[sheet].iter_rows(values_only=True); header=next(it)
        rows=[r for r in it if r and any(x is not None for x in r)]
    finally: wb.close()
    data={}; duplicates=[]
    for r in rows:
        k=(str(r[0]).strip(),date_key(r[1]),str(r[2]).strip(),str(r[3]).strip())
        if k in data: duplicates.append(k)
        data[k]=r
    return data,duplicates

def power_calibrate(ps):
    vals=[max(float(p),0.0)**(1/0.91) for p in ps]
    total=sum(vals)
    if total<=0: raise ValueError("invalid probability vector")
    return [v/total for v in vals]

def audit(canonical_path,v26_path,tolerance=0.000051):
    canonical,cd=read_index(canonical_path,"Takim_Gucu_Tahminleri")
    v26,vd=read_index(v26_path,"Gecmis_Tahminler")
    common=set(canonical)&set(v26); only_c=set(canonical)-set(v26); only_v=set(v26)-set(canonical)
    dh=[]; da=[]; dp=[]; score=period=0; periods=Counter(); sum_error=0.0
    for k in common:
        a,b=canonical[k],v26[k]
        dh.append(abs(float(a[7])-float(b[5])))
        da.append(abs(float(a[8])-float(b[6])))
        expected=power_calibrate([a[9],a[10],a[11]])
        actual=[float(b[7])/100,float(b[8])/100,float(b[9])/100]
        dp.extend(abs(x-y) for x,y in zip(expected,actual))
        sum_error=max(sum_error,abs(sum(actual)-1))
        score+=int(str(a[12]).strip()==str(b[10]).strip())
        period+=int(str(a[13]).strip()==str(b[12]).strip())
        periods[str(b[12]).strip()]+=1
    maxh=max(dh,default=None); maxa=max(da,default=None); maxp=max(dp,default=None)
    checks={
      "same_row_count":len(canonical)==len(v26),
      "same_fixture_keys":not only_c and not only_v,
      "no_duplicate_keys":not cd and not vd,
      "home_lambda_exact":maxh==0,
      "away_lambda_exact":maxa==0,
      "top_score_exact":score==len(common),
      "period_labels_exact":period==len(common),
      "calibrated_1x2_matches_after_two_decimal_percent_rounding":maxp is not None and maxp<=tolerance,
      "probability_sums_valid_after_rounding":sum_error<=0.00011,
    }
    return {
      "schema":"v26-workbook-parity-audit-v1",
      "scope":"CANONICAL_WORKBOOK_TO_V26_AUDIT_WORKBOOK_ONLY",
      "canonical_file_sha256":sha256(canonical_path),
      "v26_file_sha256":sha256(v26_path),
      "canonical_rows":len(canonical),"v26_rows":len(v26),
      "common_fixture_keys":len(common),"canonical_only_keys":len(only_c),
      "v26_only_keys":len(only_v),"duplicate_canonical_keys":len(cd),
      "duplicate_v26_keys":len(vd),
      "home_lambda":{"exact_matches":sum(x==0 for x in dh),"max_abs_difference":maxh},
      "away_lambda":{"exact_matches":sum(x==0 for x in da),"max_abs_difference":maxa},
      "top_score":{"matches":score,"total":len(common)},
      "period_labels":{"matches":period,"total":len(common),"counts":dict(periods)},
      "one_x_two":{"calibration":"p_i^(1/0.91) / sum_j(p_j^(1/0.91))",
        "max_abs_difference_after_percent_rounding":maxp,
        "allowed_rounding_tolerance":tolerance,"max_probability_sum_error":sum_error},
      "checks":checks,"status":"PASS" if all(checks.values()) else "FAIL",
      "limitations":[
        "This is not parity evidence for GitHub offline_model_engine.py.",
        "No live provider coverage, licensing or prospective locks are certified.",
        "Both workbooks are opened read-only; no cells or formulas are modified."
      ]
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--canonical-workbook",required=True)
    p.add_argument("--v26-workbook",required=True)
    p.add_argument("--out",default="v64_v26_workbook_parity.json")
    a=p.parse_args()
    result=audit(a.canonical_workbook,a.v26_workbook)
    Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="PASS" else 2
if __name__=="__main__": raise SystemExit(main())
