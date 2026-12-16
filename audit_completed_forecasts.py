#!/usr/bin/env python3
"""Write post-kickoff audits from completed ESPN events without editing forecast locks."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from forecast_locker import audit_result

ROOT=Path(__file__).resolve().parent
LOCKS=ROOT/"forecast_locks"
AUDITS=ROOT/"post_match_audits"
ESPN=ROOT/"espn_snapshots"/"latest.json"

def parse_utc(value):
    if not isinstance(value,str):
        return None
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (TypeError,ValueError):
        return None

def audit_completed(espn_path=ESPN,lock_root=LOCKS,audit_root=AUDITS,now=None):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now=now.astimezone(timezone.utc)
    data=json.loads(Path(espn_path).read_text(encoding="utf-8"))
    events={str(e.get("event_id")):e for e in data.get("events",[]) if e.get("event_id")}
    created=[]; skipped=[]
    if not Path(lock_root).exists():
        return {"created":0,"skipped":0,"reason":"NO_LOCKS"}
    for path in sorted(Path(lock_root).glob("*.json")):
        if path.name=="latest_run.json": continue
        try: lock=json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            skipped.append({"file":path.name,"reason":"INVALID_LOCK_JSON"}); continue
        forecast_id=lock.get("forecast_id")
        event_id=str(lock.get("source_event_id") or "")
        kickoff=parse_utc(lock.get("kickoff_utc"))
        event=events.get(event_id)
        if not event:
            if kickoff and kickoff < now:
                skipped.append({"forecast_id":forecast_id,"source_event_id":event_id,
                    "kickoff_utc":lock.get("kickoff_utc"),"reason":"PAST_KICKOFF_EVENT_NOT_IN_SNAPSHOT"})
            continue
        if event.get("completed") is not True:
            if kickoff and kickoff < now:
                skipped.append({"forecast_id":forecast_id,"source_event_id":event_id,
                    "kickoff_utc":lock.get("kickoff_utc"),"reason":"PAST_KICKOFF_EVENT_NOT_COMPLETED",
                    "event_status":event.get("status_name"),"event_state":event.get("status_state")})
            continue
        teams=event.get("teams") or []
        home=next((x for x in teams if x.get("home_away")=="home"),None)
        away=next((x for x in teams if x.get("home_away")=="away"),None)
        if not home or not away or home.get("score") is None or away.get("score") is None:
            skipped.append({"forecast_id":forecast_id,"reason":"COMPLETED_EVENT_SCORE_MISSING"}); continue
        actual={"home":int(float(home["score"])),"away":int(float(away["score"])),
                "source":"ESPN","source_event_id":str(event["event_id"]),
                "source_snapshot_created_at_utc":data.get("created_at_utc")}
        try:
            audit_result(lock["forecast_id"],actual,audited_at=now.isoformat(),
                         root=audit_root,lock_root=lock_root)
            created.append(lock["forecast_id"])
        except FileExistsError:
            continue
        except Exception as exc:
            skipped.append({"forecast_id":forecast_id,"reason":f"{type(exc).__name__}: {exc}"})
    return {"created":len(created),"skipped":len(skipped),"created_forecast_ids":created,"skipped_records":skipped}

def main():
    result=audit_completed()
    AUDITS.mkdir(exist_ok=True)
    (AUDITS/"latest_run.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
