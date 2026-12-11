#!/usr/bin/env python3
"""Load recent Open-Matchday completed results as Form-only supplemental history."""
from __future__ import annotations
import csv, hashlib, json, unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

def norm(value):
    s=unicodedata.normalize("NFKD",str(value or ""))
    return "".join(c.lower() for c in s if c.isalnum())

def load_supplemental_results(workbook, manifest_path, base_rows, now=None, max_age_hours=12):
    now=now or datetime.now(timezone.utc)
    manifest_path=Path(manifest_path)
    if not manifest_path.is_file():
        return {"status":"SKIPPED","reason":"RESULTS_MANIFEST_MISSING","records":[],"counts":{}}
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    stamp=manifest.get("created_at_utc")
    if not stamp:
        return {"status":"SKIPPED","reason":"RESULTS_MANIFEST_TIMESTAMP_MISSING","records":[],"counts":{}}
    retrieved=datetime.fromisoformat(stamp.replace("Z","+00:00")).astimezone(timezone.utc)
    age_seconds=(now-retrieved).total_seconds()
    if age_seconds < -300:
        return {"status":"SKIPPED","reason":"FUTURE_RESULTS_MANIFEST_TIMESTAMP","records":[],"counts":{}}
    if age_seconds>max_age_hours*3600:
        return {"status":"SKIPPED","reason":"STALE_RESULTS_MANIFEST","records":[],"counts":{}}
    # Load only explicit Open-Matchday team-name crosswalk entries.
    from openpyxl import load_workbook
    wb=load_workbook(workbook,read_only=True,data_only=True)
    if "Takim_Adi_Denetimi" not in wb.sheetnames:
        wb.close()
        return {"status":"SKIPPED","reason":"TEAM_ALIAS_SHEET_MISSING","records":[],"counts":{}}
    ws=wb["Takim_Adi_Denetimi"]; it=ws.iter_rows(values_only=True); headers=next(it,())
    ix={str(x).strip():i for i,x in enumerate(headers) if x is not None}
    required=("Lig","Kaynak takım adı","Standart eşleşme anahtarı","Kaynak")
    if any(x not in ix for x in required):
        wb.close()
        return {"status":"SKIPPED","reason":"TEAM_ALIAS_COLUMNS_MISSING","records":[],"counts":{}}
    aliases={}; alias_conflicts=[]
    for row in it:
        if row[ix["Kaynak"]]!="Open Matchday": continue
        league=str(row[ix["Lig"]]); source=norm(row[ix["Kaynak takım adı"]]); key=str(row[ix["Standart eşleşme anahtarı"]])
        prior=aliases.get((league,source))
        if prior is not None and prior!=key:
            alias_conflicts.append({"league":league,"source_team":source,"keys":[prior,key]})
        aliases[(league,source)]=key
    wb.close()
    if alias_conflicts:
        return {"status":"FAIL","reason":"CONFLICTING_TEAM_ALIAS_CROSSWALK","records":[],"counts":{"alias_conflicts":alias_conflicts}}
    known={(r["league"],r.get("home_key",norm(r["home"]))) for r in base_rows}
    known|={(r["league"],r.get("away_key",norm(r["away"]))) for r in base_rows}
    existing={}
    for r in base_rows:
        key=(r["league"],r["date"].isoformat(),r.get("home_key",norm(r["home"])),r.get("away_key",norm(r["away"])))
        existing[key]=(int(r["hg"]),int(r["ag"]))
    root=manifest_path.parent
    added=[]; counts={"files_checked":0,"rows_seen":0,"added":0,"duplicates":0,"unmapped":0,"invalid":0,"score_conflicts":0}
    for rec in manifest.get("records",[]):
        if rec.get("dataset")!="results" or rec.get("status")!="FETCHED": continue
        counts["files_checked"]+=1
        folder=Path(str(rec.get("snapshot_dir","")))
        filename=Path(str(rec.get("file","")))
        if folder.is_absolute() or filename.is_absolute() or ".." in folder.parts or ".." in filename.parts:
            counts["invalid"]+=1; continue
        path=(root/folder/filename).resolve()
        if root.resolve() not in path.parents or not path.is_file():
            counts["invalid"]+=1; continue
        payload=path.read_bytes()
        if hashlib.sha256(payload).hexdigest()!=rec.get("sha256"):
            counts["invalid"]+=1; continue
        import io
        reader=csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
        for row in reader:
            counts["rows_seen"]+=1
            try:
                d=date.fromisoformat(row["date"][:10])
                hg=int(row["ft_home"]); ag=int(row["ft_away"])
                if hg<0 or ag<0 or d>now.date(): raise ValueError("invalid or future result")
                league=str(rec["league"])
                hk=aliases.get((league,norm(row["home"])))
                ak=aliases.get((league,norm(row["away"])))
                if not hk or not ak or (league,hk) not in known or (league,ak) not in known:
                    counts["unmapped"]+=1; continue
                key=(league,d.isoformat(),hk,ak)
                if key in existing:
                    if existing[key]!=(hg,ag): counts["score_conflicts"]+=1
                    else: counts["duplicates"]+=1
                    continue
                added.append({"league":league,"date":d,"home":row["home"],"away":row["away"],
                    "home_key":hk,"away_key":ak,"hg":hg,"ag":ag,"hxg":None,"axg":None,
                    "source":"Open-Matchday results CSV","source_retrieved_at_utc":stamp,
                    "source_file_sha256":rec["sha256"]})
                existing[key]=(hg,ag); counts["added"]+=1
            except Exception:
                counts["invalid"]+=1
    if counts["score_conflicts"]:
        return {"status":"FAIL","reason":"CANONICAL_RESULT_SCORE_CONFLICT","records":[],"counts":counts}
    return {"status":"OK","reason":None,"records":sorted(added,key=lambda r:(r["date"],r["league"],r["home"])),"counts":counts,
            "policy":"Form-only supplemental results; xG remains null; exact reviewed team aliases only; checksum-verified files; no duplicate or conflicting score overwrite.",\n            "source_manifest_sha256":hashlib.sha256(manifest_path.read_bytes()).hexdigest()}
