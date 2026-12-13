"""Injury/suspension evidence registry. Squad absence is never an injury diagnosis."""
from v64_provider_adapters import parse_aware
VALID={"confirmed_injured","confirmed_suspended","doubtful","illness_reported","returned_to_training",
       "absent_from_squad","not_in_squad_reason_unknown","unknown"}
def normalize_absence(row,kickoff_at):
    raw=row.get("status"); status=raw if raw in VALID else "unknown"
    published=row.get("published_at") or row.get("event_time"); captured=row.get("collected_at")
    pub,cap,ko=parse_aware(published),parse_aware(captured),parse_aware(kickoff_at)
    evidence=bool(row.get("source_id") and row.get("source_url") and pub and cap and ko and pub<=cap and cap<ko)
    if status in {"absent_from_squad","not_in_squad_reason_unknown"}: model="ABSENT_REASON_UNKNOWN"
    elif status in {"confirmed_injured","confirmed_suspended","doubtful","illness_reported"} and evidence: model=status.upper()
    else: model="UNKNOWN"
    return {**{k:row.get(k) for k in ("match_id","team_id","player_id","source_id","source_record_id","source_url")},
            "status":status,"model_status":model,"published_at":published,"collected_at":captured,
            "kickoff_at":kickoff_at,"confidence":row.get("confidence") if evidence else None,
            "model_eligible":bool(evidence and model not in {"UNKNOWN","ABSENT_REASON_UNKNOWN"})}
