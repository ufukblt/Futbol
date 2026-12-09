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

def audit_completed(espn_path=ESPN,lock_root=LOCKS,audit_root=AUDITS,now=None):
    now=now or datetime.now(timezone.utc)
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
        event=events.get(str(lock.get("source_event_id")))
        if not event or event.get("completed") is not True:
            continue
        teams=event.get("teams") or []
        home=next((x for x in teams if x.get("home_away")=="home"),None)
        away=next((x for x in teams if x.get("home_away")=="away"),None)
        if not home or not away or home.get("score") is None or away.get("score") is None:
            skipped.append({"forecast_id":lock.get("forecast_id"),"reason":"COMPLETED_EVENT_SCORE_MISSING"}); continue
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
            skipped.append({"forecast_id":lock.get("forecast_id"),"reason":f"{type(exc).__name__}: {exc}"})
    return {"created":len(created),"skipped":len(skipped),"created_forecast_ids":created,"skipped_records":skipped}

def main():
    result=audit_completed()
    AUDITS.mkdir(exist_ok=True)
    (AUDITS/"latest_run.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
