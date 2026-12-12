"""V64 odds snapshot pipeline. A single capture never becomes opening/closing movement."""
from __future__ import annotations
from collections import defaultdict
from typing import Any
from v64_provider_adapters import parse_aware

def normalize_odds_row(row: dict[str, Any], kickoff_at: str) -> dict[str, Any]:
    observed = row.get("observed_at") or row.get("event_time")
    obs, ko = parse_aware(observed), parse_aware(kickoff_at)
    price = row.get("decimal_odds")
    valid_price = isinstance(price,(int,float)) and price > 1.0
    eligible = bool(obs and ko and obs < ko and valid_price and row.get("bookmaker") and row.get("market") and row.get("outcome"))
    return {"fixture_id":row.get("fixture_id"),"provider_event_id":row.get("provider_event_id"),
            "source_id":row.get("source_id"),"bookmaker":row.get("bookmaker"),"market":row.get("market"),
            "outcome":row.get("outcome"),"decimal_odds":price if valid_price else None,
            "observed_at":observed,"collected_at":row.get("collected_at"),"kickoff_at":kickoff_at,
            "status":"VERIFIED_PRE_KICKOFF" if eligible else "UNKNOWN",
            "model_eligible":eligible,"source_record_id":row.get("source_record_id")}

def no_vig_1x2(rows: list[dict[str, Any]]) -> dict[str, float] | None:
    prices = {str(r.get("outcome")).upper():r.get("decimal_odds") for r in rows
              if r.get("model_eligible") and str(r.get("market")).lower() in {"1x2","h2h","match_winner"}}
    if not all(k in prices for k in ("1","X","2")): return None
    if not all(isinstance(prices[k],(int,float)) and prices[k] > 1 for k in ("1","X","2")): return None
    raw = {k:1.0/prices[k] for k in ("1","X","2")}
    total = sum(raw.values())
    return {k:v/total for k,v in raw.items()} if total > 0 else None

def derive_observed_window(rows: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = [r for r in rows if r.get("model_eligible") and parse_aware(r.get("observed_at"))]
    eligible.sort(key=lambda r:parse_aware(r["observed_at"]))
    if not eligible:
        return {"first_observed_at":None,"last_observed_at":None,"first_observed_prices":None,
                "last_observed_prices":None,"observed_change_pct":None,
                "true_opening_price":None,"true_closing_price":None,"status":"UNKNOWN"}
    first, last = eligible[0], eligible[-1]
    p0, p1 = first.get("decimal_odds"), last.get("decimal_odds")
    change = ((p1-p0)/p0*100.0) if isinstance(p0,(int,float)) and p0 else None
    # True market open/close are accepted only when explicitly supplied by a licensed provider.
    opening = first.get("provider_opening_price") if first.get("provider_opening_verified") else None
    closing = last.get("provider_closing_price") if last.get("provider_closing_verified") else None
    return {"first_observed_at":first.get("observed_at"),"last_observed_at":last.get("observed_at"),
            "first_observed_prices":p0,"last_observed_prices":p1,"observed_change_pct":change,
            "true_opening_price":opening,"true_closing_price":closing,
            "status":"OBSERVED_MOVEMENT_NOT_MARKET_OPEN_CLOSE" if len(eligible)>1 else "SINGLE_SNAPSHOT_NO_MOVEMENT"}

def summarize_odds(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups=defaultdict(list)
    for row in rows:
        key=(row.get("fixture_id"),row.get("bookmaker"),row.get("market"),row.get("outcome"))
        groups[key].append(row)
    return {"markets":[{"fixture_id":k[0],"bookmaker":k[1],"market":k[2],"outcome":k[3],
                        **derive_observed_window(v)} for k,v in sorted(groups.items(),key=lambda x:str(x[0]))],
            "rows_seen":len(rows),"eligible_pre_kickoff_rows":sum(bool(r.get("model_eligible")) for r in rows),
            "note":"Opening/closing odds are never inferred from one snapshot. Use explicit provider history fields or retain observed-window labels."}
