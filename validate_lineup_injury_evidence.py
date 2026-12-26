#!/usr/bin/env python3
"""Validate manual pre-match lineup/injury evidence without filling missing data."""
from __future__ import annotations
import argparse,csv,re
from datetime import datetime,timezone
from pathlib import Path

STATUSES={"CONFIRMED_LINEUP","PREDICTED_LINEUP","CONFIRMED_INJURY","REPORTED_INJURY","UNKNOWN","MISSING","UNVERIFIED"}
TYPES={"LINEUP","INJURY","SUSPENSION"}
LEAGUES={"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}
HEX64=re.compile(r"^[0-9a-f]{64}$")

def parse_utc(value,field):
    if not value: return None
    try: parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as exc: raise ValueError(f"{field}: invalid ISO timestamp") from exc
    if parsed.tzinfo is None: raise ValueError(f"{field}: timezone is required")
    return parsed.astimezone(timezone.utc)

def validate_rows(rows):
    errors=[]
    for index,row in enumerate(rows,2):
        status=(row.get("evidence_status") or "").strip().upper()
        kind=(row.get("evidence_type") or "").strip().upper()
        league=(row.get("league") or "").strip()
        if league not in LEAGUES: errors.append(f"row {index}: UNKNOWN_LEAGUE")
        if status not in STATUSES: errors.append(f"row {index}: UNKNOWN_STATUS")
        if kind not in TYPES: errors.append(f"row {index}: UNKNOWN_EVIDENCE_TYPE")
        if status in {"CONFIRMED_LINEUP","PREDICTED_LINEUP"} and kind!="LINEUP":
            errors.append(f"row {index}: LINEUP_STATUS_TYPE_MISMATCH")
        if status in {"CONFIRMED_INJURY","REPORTED_INJURY"} and kind!="INJURY":
            errors.append(f"row {index}: INJURY_STATUS_TYPE_MISMATCH")
        kickoff=parse_utc(row.get("kickoff_utc",""),"kickoff_utc")
        observed=parse_utc(row.get("observed_at_utc",""),"observed_at_utc")
        published=parse_utc(row.get("source_published_at_utc",""),"source_published_at_utc")
        if status not in {"UNKNOWN","MISSING"}:
            if not row.get("source_url"): errors.append(f"row {index}: SOURCE_URL_REQUIRED")
            if not row.get("evidence_sha256") or not HEX64.fullmatch(row["evidence_sha256"].strip()):
                errors.append(f"row {index}: EVIDENCE_SHA256_REQUIRED")
            if not row.get("canonical_match_id"): errors.append(f"row {index}: CANONICAL_MATCH_ID_REQUIRED")
            if not row.get("team_id"): errors.append(f"row {index}: TEAM_ID_REQUIRED")
            if not kickoff or not observed: errors.append(f"row {index}: PREMATCH_TIMESTAMPS_REQUIRED")
        if observed and kickoff and observed>=kickoff:
            errors.append(f"row {index}: EVIDENCE_NOT_PREMATCH")
        if published and observed and published>observed:
            errors.append(f"row {index}: PUBLISHED_AFTER_OBSERVED")
        if kind=="LINEUP" and status in {"CONFIRMED_LINEUP","PREDICTED_LINEUP"} and not row.get("player_id"):
            errors.append(f"row {index}: PLAYER_ID_REQUIRED")
    return errors

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--csv",required=True,type=Path)
    args=parser.parse_args()
    with args.csv.open(encoding="utf-8-sig",newline="") as handle:
        rows=list(csv.DictReader(handle))
    errors=validate_rows(rows)
    print({"rows":len(rows),"errors":errors,"status":"PASS" if not errors else "FAIL"})
    if errors: raise SystemExit(1)

if __name__=="__main__": main()
