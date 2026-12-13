"""Source-isolated xG facade; never blends provider records."""
from typing import Any
from v64_provider_adapters import (StrikerAPIAdapter,PitchAPIAdapter,APIFootballAdapter,
                                   XGMindAdapter,SnapshotStore,parse_aware)
ADAPTERS={"strikerapi":StrikerAPIAdapter,"pitchapi":PitchAPIAdapter,"api_football":APIFootballAdapter}
def validate_xg_observation(source_id:str,source_record_id:str|None,fixture_id:str,league:str,season:str,
                            kickoff_at:str,event_time:str|None,collected_at:str|None,values:dict[str,Any])->dict[str,Any]:
    ko,ev,cap=parse_aware(kickoff_at),parse_aware(event_time),parse_aware(collected_at)
    chronology=bool(ko and ev and cap and ev<=cap and cap<ko)
    def number(key):
        v=values.get(key)
        return v if not isinstance(v,bool) and isinstance(v,(int,float)) and v>=0 else None
    return {"source_id":source_id,"source_record_id":source_record_id,"fixture_id":fixture_id,"league":league,"season":season,
        "kickoff_at":kickoff_at,"event_time":event_time,"collected_at":collected_at,
        "xg_for":number("xg_for"),"xg_against":number("xg_against"),"shot_xg":number("shot_xg"),
        "npxg":number("npxg"),"penalty_xg":number("penalty_xg"),
        "penalty_flag":values.get("penalty_flag") if isinstance(values.get("penalty_flag"),bool) else None,
        "status":"VERIFIED_PRE_KICKOFF" if chronology else "UNKNOWN",
        "model_eligible":bool(chronology and any(number(k) is not None for k in ("xg_for","xg_against","shot_xg")))}
def persist_xg_payload(store:SnapshotStore,source_id:str,source_record_id:str|None,payload:Any,
                        event_time:str|None,kickoff_at:str|None,collected_at:str|None,storage_allowed:bool):
    return store.save(source_id,source_record_id,payload,event_time,kickoff_at,collected_at,storage_allowed)
