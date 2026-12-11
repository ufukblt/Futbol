#!/usr/bin/env python3
"""Fail-visible preflight for the private canonical football workbook.

This script never edits, copies, uploads, or prints workbook contents. It reports
only file hash, sheet/column presence, and row counts needed by the lock pipeline.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
DEFAULT_WORKBOOK = ROOT / "data" / "2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
REQUIRED_SHEET = "Mac_Duzeyi"
REQUIRED_COLUMNS = [
    "Lig", "Tarih", "Ev Sahibi", "Deplasman",
    "Ev Gol", "Dep Gol", "Ev xG", "Dep xG",
]

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def inspect_workbook(path: Path) -> dict:
    checked_at = datetime.now(timezone.utc).isoformat()
    if not path.is_file():
        return {
            "schema": "football-workbook-preflight-v1",
            "checked_at_utc": checked_at,
            "status": "MISSING",
            "reason": "CANONICAL_WORKBOOK_NOT_PRESENT",
            "workbook_name": path.name,
            "sha256": None,
            "sheet_present": False,
            "missing_columns": REQUIRED_COLUMNS,
            "data_rows": 0,
        }

    result = {
        "schema": "football-workbook-preflight-v1",
        "checked_at_utc": checked_at,
        "status": "FAIL",
        "reason": None,
        "workbook_name": path.name,
        "sha256": sha256(path),
        "sheet_present": False,
        "missing_columns": REQUIRED_COLUMNS,
        "data_rows": 0,
    }
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        result["sheet_present"] = REQUIRED_SHEET in workbook.sheetnames
        if not result["sheet_present"]:
            result["reason"] = "REQUIRED_SHEET_MISSING"
            workbook.close()
            return result
        sheet = workbook[REQUIRED_SHEET]
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, ())
        header_index = {str(value).strip(): i for i, value in enumerate(headers) if value is not None}
        result["missing_columns"] = [column for column in REQUIRED_COLUMNS if column not in header_index]
        if result["missing_columns"]:
            result["reason"] = "REQUIRED_COLUMNS_MISSING"
            workbook.close()
            return result
        data_rows = 0
        for row in rows:
            if row and row[header_index["Lig"]] is not None:
                data_rows += 1
        result["data_rows"] = data_rows
        workbook.close()
        if data_rows == 0:
            result["reason"] = "NO_MATCH_ROWS"
            return result
        result["status"] = "PASS"
        result["reason"] = None
        return result
    except Exception as exc:
        result["reason"] = "WORKBOOK_READ_ERROR"
        result["error_type"] = type(exc).__name__
        return result

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", default=str(DEFAULT_WORKBOOK))
    parser.add_argument("--json-out")
    parser.add_argument("--strict", action="store_true",
                        help="exit nonzero unless the canonical workbook passes")
    args = parser.parse_args()
    report = inspect_workbook(Path(args.workbook))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_out:
        output = Path(args.json_out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" or not args.strict else 2

if __name__ == "__main__":
    raise SystemExit(main())
