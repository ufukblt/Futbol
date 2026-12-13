#!/usr/bin/env python3
"""Private StrikerAPI five-league events freshness and credit preflight."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from strikerapi_collector import post, utc_now

LEAGUES = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
COST_PER_SCHEDULE_QUERY = 2
COST_PER_SHOT_MATCH = 10
MAX_HISTORY_PER_CLUB = 4
TARGET_CLUBS = 10


def credits_remaining(headers):
    for key, value in (headers or {}).items():
        if str(key).casefold() == "x-credits-remaining":
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def unwrap(payload):
    return payload.get("data", payload) if isinstance(payload, dict) else {}


def run(api_key, call=post):
    results = []
    errors = []
    remaining = None
    calls = 0

    for league, slug in LEAGUES.items():
        try:
            payload, http_status, headers = call(
                "get_data_status", {"league": slug}, api_key
            )
            calls += 1
            remaining = credits_remaining(headers)
            data = unwrap(payload)
            datasets = data.get("datasets") if isinstance(data, dict) else None
            if not isinstance(datasets, list):
                raise ValueError("get_data_status response has no datasets list")
            event_data = next(
                (item for item in datasets
                 if isinstance(item, dict) and item.get("dataset") == "events"),
                None,
            )
            if event_data is None:
                results.append({
                    "league": league,
                    "events_status": "MISSING_EVENTS_DATASET",
                    "events_last_updated": None,
                })
            else:
                results.append({
                    "league": league,
                    "events_status": str(event_data.get("status") or "UNKNOWN").casefold(),
                    "events_last_updated": event_data.get("last_updated"),
                })
        except Exception as exc:
            errors.append({"league": league, "error": str(exc)[:200]})
            results.append({
                "league": league,
                "events_status": "QUERY_ERROR",
                "events_last_updated": None,
            })

        # If the provider does not expose a balance header, stop rather than
        # assuming the monthly allowance is untouched.
        if remaining is None:
            errors.append({
                "league": league,
                "error": "MISSING_X_CREDITS_REMAINING_HEADER",
            })
            break

    all_fresh = (
        len(results) == len(LEAGUES)
        and all(row["events_status"] == "fresh" for row in results)
        and not errors
    )
    schedule_reserve = TARGET_CLUBS * COST_PER_SCHEDULE_QUERY
    history_last = 0
    event_budget = 0
    if remaining is not None:
        history_last = min(
            MAX_HISTORY_PER_CLUB,
            max(0, (remaining - schedule_reserve) // (TARGET_CLUBS * COST_PER_SHOT_MATCH)),
        )
        event_budget = history_last * TARGET_CLUBS * COST_PER_SHOT_MATCH

    ready = all_fresh and history_last >= 1
    return {
        "schema": "strikerapi-pit-preflight-v1",
        "checked_at_utc": utc_now(),
        "status": "READY" if ready else "HOLD",
        "leagues_checked": len(results),
        "events_fresh_all_leagues": all_fresh,
        "events_status": results,
        "preflight_calls": calls,
        "preflight_credits_estimated": calls,
        "credits_remaining_after_preflight": remaining,
        "schedule_credit_reserve": schedule_reserve,
        "history_matches_per_club": history_last,
        "event_credit_budget": event_budget,
        "target_clubs": TARGET_CLUBS,
        "errors": errors,
        "raw_provider_payloads_saved": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="/tmp/strikerapi_pit_preflight.json")
    args = parser.parse_args()
    key = os.environ.get("STRIKERAPI_API_KEY", "")
    if not key:
        parser.error("STRIKERAPI_API_KEY is required as a private environment variable")
    report = run(key)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "leagues_checked": report["leagues_checked"],
        "events_fresh_all_leagues": report["events_fresh_all_leagues"],
        "history_matches_per_club": report["history_matches_per_club"],
        "event_credit_budget": report["event_credit_budget"],
        "errors": report["errors"],
    }, ensure_ascii=False))
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write(f"ready={'true' if report['status'] == 'READY' else 'false'}\n")
            stream.write(f"last={report['history_matches_per_club']}\n")
            stream.write(f"event_credits={report['event_credit_budget']}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## StrikerAPI PIT preflight\n\n")
            stream.write(f"- Status: **{report['status']}**\n")
            stream.write(f"- Event dataset fresh across five leagues: {report['events_fresh_all_leagues']}\n")
            stream.write(f"- History matches per target club: {report['history_matches_per_club']}\n")
            stream.write(f"- Shot-event credit budget: {report['event_credit_budget']}\n")
            for row in report["events_status"]:
                stream.write(f"- {row['league']}: {row['events_status']} (last updated: {row['events_last_updated']})\n")
            for error in report["errors"]:
                stream.write(f"- Warning: {error['league']}: {error['error']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
