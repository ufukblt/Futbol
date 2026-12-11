#!/usr/bin/env python3
"""Strict, fail-visible validation for the private canonical football workbook."""
from __future__ import annotations
import argparse, hashlib, json, math
from datetime import date, datetime, timezone
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
REQUIRED_SHEET="Mac_Duzeyi"
REQUIRED_COLUMNS=("Lig","Tarih","Ev Sahibi","Deplasman","Ev Gol","Dep Gol","Ev xG","Dep xG")
EXPECTED_CANONICAL_SHA256="20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2"
EXPECTED_DATA_ROWS=529

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def inspect_workbook(path, expected_sha=EXPECTED_CANONICAL_SHA256, expected_rows=EXPECTED_DATA_ROWS):
    path=Path(path); stamp=datetime.now(timezone.utc).isoformat()
    base={"schema":"football-workbook-preflight-v2","checked_at_utc":stamp,"workbook_name":path.name,
          "status":"FAIL","reason":None,"sha256":None,"sheet_present":False,"missing_columns":list(REQUIRED_COLUMNS),
          "data_rows":0,"null_core_cells":0,"duplicate_fixture_keys":0,"negative_xg_cells":0,"expected_rows":expected_rows}
    if not path.is_file():
        base.update(status="MISSING",reason="CANONICAL_WORKBOOK_NOT_PRESENT")
        return base
    base["sha256"]=sha256(path)
    if expected_sha and base["sha256"]!=expected_sha:
        base["reason"]="CANONICAL_SHA256_MISMATCH"
        base["expected_sha256"]=expected_sha
        return base
    try:
        wb=load_workbook(path,read_only=True,data_only=True)
        if REQUIRED_SHEET not in wb.sheetnames:
            base["reason"]="REQUIRED_SHEET_MISSING"; wb.close(); return base
        base["sheet_present"]=True
        ws=wb[REQUIRED_SHEET]; it=ws.iter_rows(values_only=True); headers=next(it,())
        ix={str(v).strip():i for i,v in enumerate(headers) if v is not None}
        base["missing_columns"]=[c for c in REQUIRED_COLUMNS if c not in ix]
        if base["missing_columns"]:
            base["reason"]="REQUIRED_COLUMNS_MISSING"; wb.close(); return base
        seen=set()
        for row in it:
            if not row or row[ix["Lig"]] is None: continue
            base["data_rows"]+=1
            vals=[row[ix[c]] if ix[c]<len(row) else None for c in REQUIRED_COLUMNS]
            if any(v is None for v in vals): base["null_core_cells"]+=sum(v is None for v in vals)
            key=tuple(str(row[ix[c]]).strip() for c in ("Lig","Tarih","Ev Sahibi","Deplasman"))
            if key in seen: base["duplicate_fixture_keys"]+=1
            seen.add(key)
            for c in ("Ev xG","Dep xG"):
                v=row[ix[c]] if ix[c]<len(row) else None
                try:
                    if v is not None and float(v)<0: base["negative_xg_cells"]+=1
                except (TypeError,ValueError): base["null_core_cells"]+=1
        wb.close()
    except Exception as exc:
        base["reason"]="WORKBOOK_READ_ERROR"; base["error_type"]=type(exc).__name__; return base
    failures=[]
    if base["data_rows"]!=expected_rows: failures.append("ROW_COUNT_MISMATCH")
    if base["null_core_cells"]: failures.append("NULL_OR_INVALID_CORE_CELLS")
    if base["duplicate_fixture_keys"]: failures.append("DUPLICATE_FIXTURE_KEYS")
    if base["negative_xg_cells"]: failures.append("NEGATIVE_XG")
    if failures: base["reason"]=";".join(failures); return base
    base.update(status="PASS",reason=None)
    return base

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    p.add_argument("--json-out")
    p.add_argument("--expected-sha256",default=EXPECTED_CANONICAL_SHA256)
    p.add_argument("--expected-rows",type=int,default=EXPECTED_DATA_ROWS)
    p.add_argument("--strict",action="store_true")
    a=p.parse_args()
    report=inspect_workbook(a.workbook,a.expected_sha256,a.expected_rows)
    rendered=json.dumps(report,ensure_ascii=False,indent=2); print(rendered)
    if a.json_out:
        out=Path(a.json_out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(rendered+"\n",encoding="utf-8")
    return 0 if report["status"]=="PASS" or not a.strict else 2
if __name__=="__main__": raise SystemExit(main())
