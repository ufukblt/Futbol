"""Source-isolated xG adapter facade and pre-kickoff observation validator."""
from __future__ import annotations
from typing import Any
from v64_provider_adapters import (StrikerAPIAdapter, PitchAPIAdapter, APIFootballAdapter,
                                   XGMindAdapter, SnapshotStore, parse_aware)

ADAPTERS = {
    "strikerapi": StrikerAPIAdapter,
    "pitchapi": PitchAPIAdapter,
    "api_football": APIFootballAdapter,
}

def validate_xg_observation(source_id: str, source_record_id: str | None,
                            fixture_id: str, league: str, season: str,
                            kickoff_at: str, event_time: str | None,
                            collected_at: str | None, values: dict[str, Any]) -> dict[str, Any]:
    """Keep source-specific fields separate; reject target-match post-kickoff leakage."""
    kickoff, event, captured = parse_aware(kickoff_at), parse_aware(event_time), parse_aware(collected_at)
    chronology_ok = bool(kickoff and event and captured and event <= kickoff and captured <= kickoff)
    def numeric_or_none(key):
        value = values.get(key)
        return value if isinstance(value, (int, float)) and value >= 0 else None
    return {
        "source_id": source_id, "source_record_id": source_record_id,
        "fixture_id": fixture_id, "league": league, "season": season,
        "kickoff_at": kickoff_at, "event_time": event_time, "collected_at": collected_at,
        "xg_for": numeric_or_none("xg_for"), "xg_against": numeric_or_none("xg_against"),
        "shot_xg": numeric_or_none("shot_xg"), "npxg": numeric_or_none("npxg"),
        "penalty_xg": numeric_or_none("penalty_xg"),
        "penalty_flag": values.get("penalty_flag") if isinstance(values.get("penalty_flag"), bool) else None,
        "status": "VERIFIED_PRE_KICKOFF" if chronology_ok else "UNKNOWN",
        "model_eligible": chronology_ok and any(numeric_or_none(k) is not None for k in ("xg_for","xg_against","shot_xg"))
    }

def persist_xg_payload(store: SnapshotStore, source_id: str, source_record_id: str | None,
                       payload: Any, event_time: str | None, kickoff_at: str | None,
                       collected_at: str | None, storage_allowed: bool):
    return store.save(source_id, source_record_id, payload, event_time, kickoff_at,
                      collected_at, storage_allowed=storage_allowed)
