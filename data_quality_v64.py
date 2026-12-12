#!/usr/bin/env python3
"""Fail-closed validation helpers for canonical fixture and observation rows."""
from __future__ import annotations
import math
from canonical_match_id import parse_aware_datetime

VALID_STATUSES = {"SCHEDULED", "IN_PLAY", "COMPLETED", "POSTPONED", "CANCELLED", "ABANDONED"}
MODEL_ELIGIBLE_STATUSES = {"VERIFIED"}


def validate_fixture(row):
    errors = []
    required = ("league_id", "season_id", "home_team_id", "away_team_id", "match_status", "kickoff_utc")
    for key in required:
        if not row.get(key):
            errors.append(f"MISSING_{key.upper()}")
    if row.get("home_team_id") and row.get("home_team_id") == row.get("away_team_id"):
        errors.append("SAME_HOME_AWAY_TEAM")
    if row.get("match_status") and row["match_status"] not in VALID_STATUSES:
        errors.append("INVALID_MATCH_STATUS")
    if row.get("kickoff_utc"):
        try:
            parse_aware_datetime(row["kickoff_utc"])
        except ValueError:
            errors.append("INVALID_OR_NAIVE_KICKOFF")
    return {"valid": not errors, "errors": errors}


def validate_observation(row, prediction_cutoff_utc=None, kickoff_utc=None):
    errors = []
    required = ("source_id", "source_record_id", "snapshot_id", "captured_at_utc",
                "data_status", "license_status", "validation_status")
    for key in required:
        if row.get(key) is None or row.get(key) == "":
            errors.append(f"MISSING_{key.upper()}")
    captured = event = cutoff = None
    try:
        if row.get("captured_at_utc"):
            captured = parse_aware_datetime(row["captured_at_utc"], "captured_at_utc")
    except ValueError:
        errors.append("INVALID_OR_NAIVE_CAPTURE_TIME")
    try:
        if row.get("event_at_utc"):
            event = parse_aware_datetime(row["event_at_utc"], "event_at_utc")
    except ValueError:
        errors.append("INVALID_OR_NAIVE_EVENT_TIME")
    if prediction_cutoff_utc is not None:
        try:
            cutoff = parse_aware_datetime(prediction_cutoff_utc, "prediction_cutoff_utc")
        except ValueError:
            errors.append("INVALID_OR_NAIVE_PREDICTION_CUTOFF")
    if kickoff_utc is not None:
        try:
            kickoff = parse_aware_datetime(kickoff_utc, "kickoff_utc")
            if cutoff is not None and cutoff >= kickoff:
                errors.append("PREDICTION_CUTOFF_NOT_PRE_KICKOFF")
        except ValueError:
            errors.append("INVALID_OR_NAIVE_KICKOFF")
    if cutoff is not None:
        if captured is not None and captured > cutoff:
            errors.append("CAPTURE_AFTER_PREDICTION_CUTOFF")
        if event is not None and event > cutoff:
            errors.append("EVENT_AFTER_PREDICTION_CUTOFF")
    value = row.get("numeric_value")
    if value is not None:
        try:
            numeric = float(value)
            if not math.isfinite(numeric):
                errors.append("NONFINITE_NUMERIC_VALUE")
            elif numeric < 0:
                errors.append("NEGATIVE_NUMERIC_VALUE")
        except (TypeError, ValueError):
            errors.append("INVALID_NUMERIC_VALUE")
    status = row.get("data_status")
    if status not in {"VERIFIED", "UNVERIFIED", "MISSING", "UNKNOWN", "NOT_AVAILABLE", "CONFLICT"}:
        errors.append("INVALID_DATA_STATUS")
    record_valid = not errors
    model_eligible = record_valid and status in MODEL_ELIGIBLE_STATUSES and value is not None
    return {"record_valid": record_valid, "model_eligible": model_eligible, "errors": errors}
