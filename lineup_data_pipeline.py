"""Lineup roles and minutes normalized without inferring availability."""
from v64_provider_adapters import parse_aware
ROLES={"confirmed_starting_xi","probable_starting_xi","substitute","squad_member","unknown"}
def normalize_lineup_record(row,kickoff_at):
    published=row.get("published_at") or row.get("event_time"); captured=row.get("collected_at")
    pub,cap,ko=parse_aware(published),parse_aware(captured),parse_aware(kickoff_at)
    role=row.get("lineup_role") if row.get("lineup_role") in ROLES else "unknown"
    valid=bool(pub and cap and ko and pub<=cap<ko and row.get("source_url") and row.get("source_id"))
    prob=row.get("play_probability")
    if isinstance(prob,bool) or not isinstance(prob,(int,float)) or not 0<=prob<=1 or not valid: prob=None
    status="VERIFIED_PRE_KICKOFF" if valid and role!="unknown" else "UNKNOWN"
    return {**{k:row.get(k) for k in ("match_id","team_id","player_id","source_id","source_record_id","source_url")},
            "lineup_role":role,"play_probability":prob,"published_at":published,"collected_at":captured,
            "kickoff_at":kickoff_at,"status":status,
            "model_eligible":bool(status=="VERIFIED_PRE_KICKOFF" and role in {"confirmed_starting_xi","probable_starting_xi"})}
def player_minutes_summary(rows,before_kickoff):
    cutoff=parse_aware(before_kickoff); eligible=[]
    for r in rows:
        d=parse_aware(r.get("kickoff_at")); m=r.get("minutes")
        if cutoff and d and d<cutoff and not isinstance(m,bool) and isinstance(m,(int,float)) and m>=0: eligible.append((d,m))
    eligible.sort(reverse=True)
    if not eligible:return {"last_match_minutes":None,"last5_minutes":None,"matches_available":0,"status":"UNKNOWN"}
    return {"last_match_minutes":eligible[0][1],"last5_minutes":sum(x[1] for x in eligible[:5]) if len(eligible)>=5 else None,
            "matches_available":len(eligible),"status":"VERIFIED" if len(eligible)>=5 else "PARTIAL"}
