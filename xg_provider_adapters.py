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
        "npxg":number("npxg"),"penalty_xg":number("penalty_xg"),"xgot":number("xgot"),
        "penalty_flag":values.get("penalty_flag") if isinstance(values.get("penalty_flag"),bool) else None,
        "status":"VERIFIED_PRE_KICKOFF" if chronology else "UNKNOWN",
        "model_eligible":bool(chronology and any(number(k) is not None for k in ("xg_for","xg_against","shot_xg")))}
def persist_xg_payload(store:SnapshotStore,source_id:str,source_record_id:str|None,payload:Any,
                        event_time:str|None,kickoff_at:str|None,collected_at:str|None,storage_allowed:bool):
    return store.save(source_id,source_record_id,payload,event_time,kickoff_at,collected_at,storage_allowed)

def normalize_pitchapi_shot(shot:dict[str,Any],fixture_id:str,league:str,season:str,
                            kickoff_at:str,event_time:str|None,collected_at:str|None)->dict[str,Any]:
    """Map documented PitchAPI shot fields without inventing missing xG/xGOT."""
    situation=shot.get("situation")
    penalty=True if situation=="Penalty" else False if isinstance(situation,str) and situation else None
    xg=shot.get("expected_goals")
    valid_xg=xg if not isinstance(xg,bool) and isinstance(xg,(int,float)) and 0<=xg<=1 else None
    values={"shot_xg":valid_xg,"xgot":(shot.get("expected_goals_on_target") if not isinstance(shot.get("expected_goals_on_target"),bool) and isinstance(shot.get("expected_goals_on_target"),(int,float)) and 0<=shot.get("expected_goals_on_target")<=1 else None),
            "penalty_flag":penalty,
            "penalty_xg":valid_xg if penalty is True else None,
            "npxg":valid_xg if penalty is False else None}
    out=validate_xg_observation("pitchapi",shot.get("id"),fixture_id,league,season,
                                kickoff_at,event_time,collected_at,values)
    out.update({"team_id":shot.get("team_id"),
                "player_id":(shot.get("player") or {}).get("id") if isinstance(shot.get("player"),dict) else None,
                "situation":situation,"xgot":out.get("xgot")})
    return out
