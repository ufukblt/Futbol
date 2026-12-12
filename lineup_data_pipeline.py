"""V64 lineup evidence normalizer. Confirmed XI, projected XI and substitutes stay distinct."""
from __future__ import annotations
from typing import Any
from v64_provider_adapters import parse_aware
ALLOWED_ROLES={"confirmed_starting_xi","probable_starting_xi","substitute","squad_member","unknown"}
def normalize_lineup_record(row:dict[str,Any],kickoff_at:str)->dict[str,Any]:
    published=row.get("published_at") or row.get("event_time"); captured=row.get("collected_at")
    pub,cap,ko=parse_aware(published),parse_aware(captured),parse_aware(kickoff_at)
    role=row.get("lineup_role") if row.get("lineup_role") in ALLOWED_ROLES else "unknown"
    valid_pre=bool(pub and cap and ko and pub<=ko and cap<=ko)
    status="VERIFIED_PRE_KICKOFF" if valid_pre and role!="unknown" else "UNKNOWN"
    probability=row.get("play_probability")
    if not isinstance(probability,(int,float)) or not 0<=probability<=1 or not valid_pre: probability=None
    return {"match_id":row.get("match_id"),"team_id":row.get("team_id"),"player_id":row.get("player_id"),
        "lineup_role":role,"play_probability":probability,"source_id":row.get("source_id"),
        "source_record_id":row.get("source_record_id"),"published_at":published,"collected_at":captured,
        "kickoff_at":kickoff_at,"status":status,
        "model_eligible":bool(status=="VERIFIED_PRE_KICKOFF" and role in {"confirmed_starting_xi","probable_starting_xi"})}
def player_minutes_summary(rows:list[dict[str,Any]],before_kickoff:str)->dict[str,Any]:
    cutoff=parse_aware(before_kickoff); eligible=[]
    for row in rows:
        played_at,minutes=parse_aware(row.get("kickoff_at")),row.get("minutes")
        if cutoff and played_at and played_at<cutoff and isinstance(minutes,(int,float)) and minutes>=0: eligible.append((played_at,minutes))
    eligible.sort(key=lambda x:x[0],reverse=True)
    if not eligible:return {"last_match_minutes":None,"last5_minutes":None,"matches_available":0,"status":"UNKNOWN"}
    return {"last_match_minutes":eligible[0][1],"last5_minutes":sum(x[1] for x in eligible[:5]) if len(eligible)>=5 else None,
        "matches_available":len(eligible),"status":"VERIFIED" if len(eligible)>=5 else "PARTIAL"}
