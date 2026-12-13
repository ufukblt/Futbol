#!/usr/bin/env python3
"""Normalize timestamped PitchAPI predicted/confirmed starting XIs without leakage."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path
from pitchapi_xg_normalizer import TARGET_LEAGUES_BY_ID, read_payload

def iso_dt(value):
    if not isinstance(value, str):
        return None
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
        if d.tzinfo is None:
            d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except ValueError:
        return None

def kickoff(summary):
    d=summary.get("date")
    t=summary.get("time_utc")
    if isinstance(t,str):
        parsed=iso_dt(t)
        if parsed:
            return parsed
        if isinstance(d,str):
            parsed=iso_dt(d+"T"+t+("Z" if not t.endswith("Z") else ""))
            if parsed:
                return parsed
    return iso_dt(d)

def parse_player(p):
    if not isinstance(p,dict):
        return None
    pid=p.get("player_id") or p.get("id")
    if pid is None:
        return None
    def coord(k):
        v=p.get(k)
        if v is None:
            return None
        try:
            n=float(v)
        except (TypeError,ValueError):
            return None
        return n if 0.0 <= n <= 1.0 else None
    pos=p.get("position_id")
    try:
        pos=int(pos) if pos is not None else None
    except (TypeError,ValueError):
        pos=None
    return {
        "player_id":str(pid),
        "name":str(p.get("name") or p.get("display_name") or ""),
        "shirt_number":str(p.get("shirt_number")) if p.get("shirt_number") is not None else None,
        "position_id":pos,
        "is_captain":bool(p.get("is_captain",False)),
        "pitch_x":coord("pitch_x"),
        "pitch_y":coord("pitch_y"),
    }

def parse_side(side):
    if not isinstance(side,dict) or not isinstance(side.get("confirmed"),bool):
        return None,"LINEUP_SCHEMA_UNKNOWN"
    starters_raw=side.get("starters")
    if not isinstance(starters_raw,list):
        return None,"STARTERS_NOT_LIST"
    starters=[parse_player(p) for p in starters_raw]
    if any(p is None for p in starters):
        return None,"STARTER_ID_MISSING"
    ids=[p["player_id"] for p in starters]
    if len(starters)!=11 or len(set(ids))!=11:
        return None,"STARTING_XI_NOT_11_UNIQUE"
    bench_raw=side.get("subs",side.get("bench",[]))
    if not isinstance(bench_raw,list):
        bench_raw=[]
    bench=[p for p in (parse_player(x) for x in bench_raw) if p is not None]
    coach=side.get("coach")
    if isinstance(coach,dict):
        coach=coach.get("name")
    return {
        "confirmed":side["confirmed"],
        "lineup_type":side.get("lineup_type"),
        "formation":side.get("formation"),
        "coach":str(coach) if coach else None,
        "starters":starters,
        "bench":bench,
    },None

def normalize(snapshot: Path):
    manifest=json.loads((snapshot/"manifest.json").read_text(encoding="utf-8"))
    records={r.get("source_key"):r for r in manifest.get("records",[])}
    lineups=[]
    rejects=[]
    for key,record in records.items():
        if not key.startswith("matches/") or key.endswith("/lineups"):
            continue
        match_id=key.split("/")[1]
        lineup_record=records.get(f"matches/{match_id}/lineups")
        if not lineup_record:
            continue
        if record.get("http_status")!=200 or lineup_record.get("http_status")!=200:
            rejects.append({"match_id":match_id,"reason":"NON_200_ENDPOINT"})
            continue
        summary=read_payload(snapshot,record)
        payload=read_payload(snapshot,lineup_record)
        if not isinstance(summary,dict) or not isinstance(summary.get("data"),dict):
            rejects.append({"match_id":match_id,"reason":"INVALID_MATCH_SUMMARY"})
            continue
        d=summary["data"]
        league=d.get("league") if isinstance(d.get("league"),dict) else {}
        league_id=str(league.get("id") or "")
        league_name=TARGET_LEAGUES_BY_ID.get(league_id)
        if not league_name:
            rejects.append({"match_id":match_id,"reason":"NON_TARGET_COMPETITION_ID"})
            continue
        start=kickoff(d)
        observed=iso_dt(lineup_record.get("retrieved_at_utc"))
        if not start or not observed:
            rejects.append({"match_id":match_id,"reason":"TIMESTAMP_UNVERIFIED"})
            continue
        if start <= observed:
            rejects.append({"match_id":match_id,"reason":"NOT_PRE_KICKOFF"})
            continue
        data=payload.get("data") if isinstance(payload,dict) else None
        if not isinstance(data,dict):
            rejects.append({"match_id":match_id,"reason":"LINEUP_DATA_UNAVAILABLE"})
            continue
        home,status_home=parse_side(data.get("home"))
        away,status_away=parse_side(data.get("away"))
        if status_home or status_away:
            rejects.append({"match_id":match_id,"reason":status_home or status_away})
            continue
        home_team=d.get("home_team") or {}
        away_team=d.get("away_team") or {}
        if not home_team.get("id") or not away_team.get("id"):
            rejects.append({"match_id":match_id,"reason":"TEAM_IDENTITY_UNRESOLVED"})
            continue
        if home["confirmed"] and away["confirmed"]:
            status="CONFIRMED_BOTH"
        elif not home["confirmed"] and not away["confirmed"]:
            status="PREDICTED_BOTH"
        else:
            status="MIXED"
        lineups.append({
            "match_id":match_id,"league_id":league_id,"league":league_name,
            "kickoff_utc":start.isoformat().replace("+00:00","Z"),
            "home_team_id":str(home_team["id"]),"home_team":str(home_team.get("name") or ""),
            "away_team_id":str(away_team["id"]),"away_team":str(away_team.get("name") or ""),
            "lineup_status":status,
            "home_confirmed":home["confirmed"],"away_confirmed":away["confirmed"],
            "home_formation":home["formation"],"away_formation":away["formation"],
            "home_lineup_type":home["lineup_type"],"away_lineup_type":away["lineup_type"],
            "home_coach":home["coach"],"away_coach":away["coach"],
            "home_starters":home["starters"],"away_starters":away["starters"],
            "home_bench":home["bench"],"away_bench":away["bench"],
            "observed_at_utc":observed.isoformat().replace("+00:00","Z"),
            "lineup_payload_sha256":lineup_record.get("sha256"),
            "match_payload_sha256":record.get("sha256"),
            "source_url":f"https://api.pitchapi.dev/v1/matches/{match_id}/lineups",
        })
    lineups.sort(key=lambda x:(x["kickoff_utc"],x["match_id"]))
    return {
        "schema":"pitchapi-pre-match-lineup-v1",
        "created_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
        "source_window":manifest.get("window"),
        "lineups_normalized":len(lineups),
        "lineups_rejected":len(rejects),
        "lineups":lineups,
        "rejections":rejects,
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--snapshot",required=True)
    ap.add_argument("--out",required=True)
    args=ap.parse_args()
    result=normalize(Path(args.snapshot))
    target=Path(args.out)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    from collections import Counter
    audit={k:result[k] for k in ("source_window","lineups_normalized","lineups_rejected")}
    audit["rejection_reason_counts"]=dict(Counter(x.get("reason","UNKNOWN") for x in result["rejections"]))
    audit["sample_rejections"]=result["rejections"][:5]
    print(json.dumps(audit,ensure_ascii=False))

if __name__=="__main__":
    main()
