"""V64 injury/suspension evidence registry. Squad absence is not a diagnosis."""
from __future__ import annotations
from typing import Any
from v64_provider_adapters import parse_aware

VALID_STATUSES = {"confirmed_injured","confirmed_suspended","doubtful","illness_reported",
                  "returned_to_training","absent_from_squad","not_in_squad_reason_unknown","unknown"}

def normalize_absence(row: dict[str, Any], kickoff_at: str) -> dict[str, Any]:
    raw_status = row.get("status")
    status = raw_status if raw_status in VALID_STATUSES else "unknown"
    published = row.get("published_at") or row.get("event_time")
    captured = row.get("collected_at")
    pub, cap, ko = parse_aware(published), parse_aware(captured), parse_aware(kickoff_at)
    evidence_ok = bool(row.get("source_url") and pub and cap and ko and pub <= ko and cap <= ko)
    if status in {"absent_from_squad","not_in_squad_reason_unknown"}: model_status = "ABSENT_REASON_UNKNOWN"
    elif status in {"confirmed_injured","confirmed_suspended","doubtful","illness_reported"} and evidence_ok:
        model_status = status.upper()
    else: model_status = "UNKNOWN"
    return {"match_id":row.get("match_id"),"team_id":row.get("team_id"),"player_id":row.get("player_id"),
            "status":status,"model_status":model_status,"source_id":row.get("source_id"),
            "source_record_id":row.get("source_record_id"),"source_url":row.get("source_url"),
            "published_at":published,"collected_at":captured,"confidence":row.get("confidence") if evidence_ok else None,
            "model_eligible":bool(evidence_ok and model_status not in {"UNKNOWN","ABSENT_REASON_UNKNOWN"})}
