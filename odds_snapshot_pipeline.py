"""Pre-kickoff odds snapshots; distinguish observed changes from true open/close."""
from collections import defaultdict
from v64_provider_adapters import parse_aware
def normalize_odds_row(row,kickoff_at):
    stamp=row.get("observed_at") or row.get("event_time")
    obs,cap,ko=parse_aware(stamp),parse_aware(row.get("collected_at")),parse_aware(kickoff_at)
    event=parse_aware(row.get("event_time") or stamp)
    p=row.get("decimal_odds"); valid=not isinstance(p,bool) and isinstance(p,(int,float)) and p>1
    chronology=bool(obs and event and cap and ko and obs<=cap<ko and event<=cap and event<ko)
    ok=bool(chronology and valid and row.get("source_id") and (row.get("source_record_id") or row.get("provider_event_id")) and row.get("bookmaker") and row.get("market") and row.get("outcome"))
    return {**{k:row.get(k) for k in ("fixture_id","provider_event_id","source_id","bookmaker","market","outcome","source_record_id")},
            "decimal_odds":p if valid else None,"observed_at":stamp,"event_time":row.get("event_time") or stamp,
            "collected_at":row.get("collected_at"),"kickoff_at":kickoff_at,
            "status":"VERIFIED_PRE_KICKOFF" if ok else "UNKNOWN","model_eligible":ok}
def no_vig_1x2(rows):
    eligible=[r for r in rows if r.get("model_eligible") and str(r.get("market","")).lower() in {"1x2","h2h","match_winner"}]
    # Never combine fixtures, bookmakers or markets; require exactly one price per outcome.
    if any(not r.get("fixture_id") or not r.get("bookmaker") for r in eligible): return None
    if any(not r.get("observed_at") or not r.get("source_id") for r in eligible): return None
    scopes={(r.get("fixture_id"),r.get("bookmaker"),r.get("source_id"),str(r.get("market")).lower(),r.get("observed_at")) for r in eligible}
    if len(scopes)!=1: return None
    p={}
    for r in eligible:
        outcome=str(r.get("outcome","")).upper()
        if outcome not in {"1","X","2"} or outcome in p: return None
        value=r.get("decimal_odds")
        if isinstance(value,bool) or not isinstance(value,(int,float)) or value<=1: return None
        p[outcome]=value
    if set(p)!={"1","X","2"}: return None
    inv={k:1/p[k] for k in ("1","X","2")}; total=sum(inv.values())
    return {k:v/total for k,v in inv.items()} if total else None
def derive_observed_window(rows):
    valid=[r for r in rows if r.get("model_eligible") and parse_aware(r.get("observed_at"))]
    valid.sort(key=lambda r:parse_aware(r["observed_at"]))
    if not valid:return {"first_observed_at":None,"last_observed_at":None,"observed_change_pct":None,
                         "true_opening_price":None,"true_closing_price":None,"status":"UNKNOWN"}
    a,b=valid[0],valid[-1]; p0,p1=a.get("decimal_odds"),b.get("decimal_odds")
    change=(p1-p0)/p0*100 if len(valid)>1 and isinstance(p0,(int,float)) and p0 else None
    op=a.get("provider_opening_price") if a.get("provider_opening_verified") else None
    cl=b.get("provider_closing_price") if b.get("provider_closing_verified") else None
    return {"first_observed_at":a["observed_at"],"last_observed_at":b["observed_at"],"observed_change_pct":change,
            "true_opening_price":op,"true_closing_price":cl,
            "status":"OBSERVED_MOVEMENT_NOT_MARKET_OPEN_CLOSE" if len(valid)>1 else "SINGLE_SNAPSHOT_NO_MOVEMENT"}
def summarize_odds(rows):
    groups=defaultdict(list)
    for r in rows:groups[(r.get("fixture_id"),r.get("bookmaker"),r.get("market"),r.get("outcome"))].append(r)
    return {"markets":[{"fixture_id":k[0],"bookmaker":k[1],"market":k[2],"outcome":k[3],**derive_observed_window(v)} for k,v in sorted(groups.items(),key=lambda x:str(x[0]))],
            "rows_seen":len(rows),"eligible_pre_kickoff_rows":sum(bool(r.get("model_eligible")) for r in rows)}

def normalize_oddsrelay_change(row,kickoff_at,collected_at,fixture_id=None,home_team=None,away_team=None,history_gaps=None):
    """Map one OddsRelay change row; explicit gap-free metadata is required for model use."""
    raw_outcome=str(row.get("outcome") or "").strip()
    outcome=raw_outcome
    if raw_outcome.casefold() in {"draw","tie"}: outcome="X"
    elif raw_outcome=="1" or raw_outcome.upper()=="X" or raw_outcome=="2": outcome=raw_outcome.upper()
    elif home_team and raw_outcome.casefold()==str(home_team).casefold(): outcome="1"
    elif away_team and raw_outcome.casefold()==str(away_team).casefold(): outcome="2"
    mapped={"fixture_id":fixture_id,"provider_event_id":row.get("event_id"),
            "source_id":"oddsrelay","source_record_id":row.get("source_record_id"),
            "bookmaker":row.get("bookmaker"),"market":row.get("market"),
            "outcome":outcome,"decimal_odds":row.get("price"),
            "observed_at":row.get("timestamp"),"event_time":row.get("last_update") or row.get("timestamp"),
            "collected_at":collected_at}
    out=normalize_odds_row(mapped,kickoff_at)
    if not isinstance(history_gaps,(list,tuple)):
        out["model_eligible"]=False;out["status"]="UNKNOWN";out["history_status"]="GAP_STATUS_UNKNOWN"
        out["history_gap_count"]=None
    elif history_gaps:
        out["model_eligible"]=False;out["status"]="UNKNOWN";out["history_status"]="GAPS_PRESENT"
        out["history_gap_count"]=len(history_gaps)
    else:
        out["history_status"]="GAP_FREE";out["history_gap_count"]=0
    # Exchange rows use back_price/lay_price, not bookmaker decimal price; keep them out of 1X2 no-vig.
    return out

def normalize_oddsrelay_closing_outcome(row,kickoff_at,collected_at,fixture_id=None,home_team=None,away_team=None):
    """Map OddsRelay daily closing row; its open price is only first-seen in that UTC-day file."""
    raw_outcome=str(row.get("name") or row.get("outcome") or "").strip()
    outcome=raw_outcome
    if raw_outcome.casefold() in {"draw","tie"}: outcome="X"
    elif raw_outcome=="1" or raw_outcome.upper()=="X" or raw_outcome=="2": outcome=raw_outcome.upper()
    elif home_team and raw_outcome.casefold()==str(home_team).casefold(): outcome="1"
    elif away_team and raw_outcome.casefold()==str(away_team).casefold(): outcome="2"
    close_price=row.get("close_price")
    valid_close=not isinstance(close_price,bool) and isinstance(close_price,(int,float)) and close_price>1
    open_price=row.get("open_price")
    valid_open=not isinstance(open_price,bool) and isinstance(open_price,(int,float)) and open_price>1
    mapped={"fixture_id":fixture_id,"provider_event_id":row.get("event_id"),
            "source_id":"oddsrelay","source_record_id":row.get("source_record_id"),
            "bookmaker":row.get("bookmaker"),"market":row.get("market"),
            "outcome":outcome,"decimal_odds":close_price if valid_close else None,
            "observed_at":row.get("close_at"),"event_time":row.get("close_at"),
            "collected_at":collected_at}
    out=normalize_odds_row(mapped,kickoff_at)
    out.update({"provider_window_open_at":row.get("open_at"),
                "provider_window_open_price":open_price if valid_open else None,
                "provider_pre_kickoff_close_at":row.get("close_at"),
                "provider_pre_kickoff_close_price":close_price if valid_close else None,
                "opening_semantics":"FIRST_SEEN_IN_UTC_DAY_WINDOW",
                "closing_semantics":"LAST_PRICE_AT_OR_BEFORE_KICKOFF",
                "audit_only":not out["model_eligible"]})
    return out
