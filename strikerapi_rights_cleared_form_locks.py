#!/usr/bin/env python3
"""Create rights-cleared, immutable Form-only prospective locks.

Inputs are limited to:
- StrikerAPI 2026/27 league-stage final and scheduled fixtures/results.
- OpenFootball CC0 completed league results through 2025/26.

No ESPN, Open-Matchday, PitchAPI, xG, lineups or injury inference is used.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from forecast_locker import canonical, lock_forecast
from offline_model_engine import normalize_name, predict, team_history_freshness
from strikerapi_collector import post

LEAGUES = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
OPENFOOTBALL_IDENTITY = "2025_26"
MODEL_VERSION = "form-v2-strikerapi-openfootball-cc0"
MODEL_SCOPE = "FORM_ONLY_STRIKERAPI_OPENFOOTBALL_CC0_RIGHTS_CLEARED"
COSTS = {"get_data_status": 1, "list_games": 2, "openfootball_results": 0}


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def canonical_payload(payload: dict) -> tuple[str, str, int]:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), len(raw)


def credits_remaining(headers: dict | None) -> int | None:
    for key, value in (headers or {}).items():
        if str(key).lower() in ("x-credits-remaining", "credits-remaining", "x-credit-balance"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def extract_data(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("StrikerAPI response must be an object")
    data = payload.get("data", payload)
    if not isinstance(data, dict):
        raise ValueError("StrikerAPI data envelope must be an object")
    return data


def make_snapshot(endpoint: str, league: str | None, identity: str, params: dict,
                  payload: dict, status: int, headers: dict) -> dict:
    cost = COSTS[endpoint]
    if status != 200:
        raise RuntimeError(f"{endpoint} returned HTTP_{status}")
    retrieved = iso_utc(datetime.now(timezone.utc))
    canonical, digest, size = canonical_payload(payload)
    return {
        "endpoint": endpoint,
        "league": league,
        "identity": identity,
        "kickoff_utc": None,
        "retrieved_at_utc": retrieved,
        "request_params": params,
        "http_status": status,
        "credits_charged": cost,
        "canonical_payload": canonical,
        "payload_sha256": digest,
        "payload_bytes": size,
        "credits_remaining": credits_remaining(headers),
    }


def openfootball_payloads(csv_path: Path) -> dict[str, dict]:
    payloads = {league: [] for league in LEAGUES}
    required = {"date", "league", "home", "away", "home_goals", "away_goals", "source", "season"}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"OpenFootball CSV missing fields: {sorted(required - set(reader.fieldnames or []))}")
        for row in reader:
            league = row["league"]
            if league not in payloads:
                continue
            day = date.fromisoformat(row["date"][:10])
            if day > date(2026, 6, 30):
                raise ValueError("OpenFootball prior-results CSV contains a post-2025/26 row")
            if row["season"] != "2025-26":
                continue
            if row["source"] != "OpenFootball":
                raise ValueError("Unexpected non-OpenFootball source row")
            hg, ag = int(row["home_goals"]), int(row["away_goals"])
            if hg < 0 or ag < 0:
                raise ValueError("Negative OpenFootball score")
            payloads[league].append({
                "source": "OpenFootball",
                "league": league,
                "date": day.isoformat(),
                "home": row["home"],
                "away": row["away"],
                "home_goals": hg,
                "away_goals": ag,
                "season": row["season"],
            })
    expected_counts = {"Premier League": 380, "La Liga": 380, "Bundesliga": 306, "Serie A": 380, "Ligue 1": 306}
    for league, rows in payloads.items():
        if len(rows) != expected_counts[league]:
            raise ValueError(f"Unexpected OpenFootball 2025/26 count for {league}: {len(rows)}")
        if not rows:
            raise ValueError(f"OpenFootball prior results missing for {league}")
        keys = [(r["date"], r["home"], r["away"]) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"Duplicate OpenFootball result keys for {league}")
    return payloads


def make_openfootball_snapshot(league: str, results: list[dict]) -> dict:
    payload = {
        "schema": "openfootball-cc0-league-results-v1",
        "license": "CC0-1.0",
        "identity": OPENFOOTBALL_IDENTITY,
        "league": league,
        "results": results,
    }
    retrieved = iso_utc(datetime.now(timezone.utc))
    canonical, digest, size = canonical_payload(payload)
    return {
        "endpoint": "openfootball_results",
        "league": league,
        "identity": OPENFOOTBALL_IDENTITY,
        "kickoff_utc": None,
        "retrieved_at_utc": retrieved,
        "request_params": {"identity": OPENFOOTBALL_IDENTITY, "license": "CC0-1.0", "source": "OpenFootball"},
        "http_status": 200,
        "credits_charged": 0,
        "canonical_payload": canonical,
        "payload_sha256": digest,
        "payload_bytes": size,
        "credits_remaining": None,
    }


def game_rows(games: list[dict], league: str, *, final_only: bool) -> list[dict]:
    rows = []
    for game in games:
        if not isinstance(game, dict) or str(game.get("status", "")).casefold() != "final":
            continue
        home = game.get("home") or {}
        away = game.get("away") or {}
        hg, ag = home.get("score"), away.get("score")
        if isinstance(hg, bool) or isinstance(ag, bool) or not isinstance(hg, int) or not isinstance(ag, int):
            continue
        starts = game.get("starts_at")
        if not starts:
            continue
        day = parse_utc(starts).date()
        home_name, away_name = str(home.get("name") or "").strip(), str(away.get("name") or "").strip()
        if not home_name or not away_name:
            continue
        rows.append({
            "date": day,
            "league": league,
            "home": home_name,
            "away": away_name,
            "home_key": normalize_name(home_name),
            "away_key": normalize_name(away_name),
            "hg": hg,
            "ag": ag,
            "form_source": "strikerapi_list_games_final",
            "source_game_id": str(game.get("game_id") or ""),
        })
    return rows


def scheduled_games(payload: dict, league: str, now: datetime, horizon_hours: int) -> list[dict]:
    games = extract_data(payload).get("games")
    if not isinstance(games, list):
        raise ValueError(f"StrikerAPI scheduled games missing for {league}")
    if extract_data(payload).get("next_offset") is not None:
        raise ValueError(f"StrikerAPI scheduled games paginated for {league}; refusing partial fixture set")
    end = now + timedelta(hours=horizon_hours)
    out = []
    seen = set()
    for game in games:
        if not isinstance(game, dict) or str(game.get("status", "")).casefold() != "scheduled":
            continue
        if game.get("season") not in (2026, "2026"):
            continue
        game_id = str(game.get("game_id") or "")
        kickoff_raw = game.get("starts_at")
        home, away = game.get("home") or {}, game.get("away") or {}
        home_name, away_name = str(home.get("name") or "").strip(), str(away.get("name") or "").strip()
        home_id, away_id = str(home.get("team_id") or ""), str(away.get("team_id") or "")
        if not game_id or not kickoff_raw or not home_name or not away_name or not home_id or not away_id:
            continue
        kickoff = parse_utc(kickoff_raw)
        if kickoff <= now or kickoff > end:
            continue
        key = (game_id, kickoff.isoformat(), home_name, away_name)
        if key in seen:
            raise ValueError(f"Duplicate StrikerAPI scheduled fixture: {key}")
        seen.add(key)
        out.append({
            "game": game,
            "game_id": game_id,
            "kickoff": kickoff,
            "home": home_name,
            "away": away_name,
            "home_key": normalize_name(home_name),
            "away_key": normalize_name(away_name),
            "home_team_id": home_id,
            "away_team_id": away_id,
            "league": league,
        })
    return sorted(out, key=lambda x: (x["kickoff"], x["league"], x["home"], x["away"]))


def build_history(openfootball_results: list[dict], striker_final_payload: dict, league: str) -> list[dict]:
    history = []
    for row in openfootball_results:
        day = date.fromisoformat(row["date"])
        history.append({
            "date": day, "league": league, "home": row["home"], "away": row["away"],
            "home_key": normalize_name(row["home"]), "away_key": normalize_name(row["away"]),
            "hg": int(row["home_goals"]), "ag": int(row["away_goals"]),
            "form_source": "openfootball_cc0_prior",
        })
    data = extract_data(striker_final_payload)
    games = data.get("games")
    if not isinstance(games, list):
        raise ValueError(f"StrikerAPI final games missing for {league}")
    if data.get("next_offset") is not None:
        raise ValueError(f"StrikerAPI final games paginated for {league}; refusing partial history")
    history.extend(game_rows(games, league, final_only=True))
    history.sort(key=lambda r: (r["date"], r["league"], r["home"], r["away"]))
    return history


def create_locks_for_league(league: str, fixtures: list[dict], history: list[dict],
                            snapshot_ids: list[str], snapshot_times: list[datetime],
                            now: datetime, lock_root: Path, max_history_age_days: int = 14) -> tuple[list[dict], Counter]:
    created, skipped = [], Counter()
    cutoff = max(snapshot_times)
    for fx in fixtures:
        kickoff = fx["kickoff"]
        # Strictly exclude all results on the target's UTC calendar day.
        hist = [r for r in history if r["date"] < kickoff.date()]
        freshness = team_history_freshness(hist, league, fx["home_key"], fx["away_key"], kickoff.date(), max_history_age_days)
        if not freshness["fresh"]:
            skipped["STALE_OR_MISSING_TEAM_HISTORY"] += 1
            continue
        form = predict(hist, league, fx["home_key"], fx["away_key"], "form")
        if form is None:
            skipped["INSUFFICIENT_VERIFIED_FORM_HISTORY"] += 1
            continue
        created_at = now
        payload = {
            "forecast_id": f"form-v2-{LEAGUES[league]}-{fx['game_id']}",
            "source_event_id": f"strikerapi-2026:{fx['game_id']}",
            "created_at_utc": iso_utc(created_at),
            "input_cutoff_utc": iso_utc(cutoff),
            "kickoff_utc": iso_utc(kickoff),
            "league": league,
            "home": fx["home"],
            "away": fx["away"],
            "model_version": MODEL_VERSION,
            "source_snapshot_ids": snapshot_ids,
            "predictions": {"form": form, "xg": None, "harman50": None},
            "data_quality": {
                "model_scope": MODEL_SCOPE,
                "same_day_history_excluded": True,
                "open_matchday_used": False,
                "espn_used": False,
                "pitchapi_used": False,
                "xg_provider_used": False,
                "historical_xg": "NOT_USED",
                "fixture_identity": "STRIKERAPI_LIST_GAMES_EXACT_GAME_ID",
                "provider_home_team_id": fx["home_team_id"],
                "provider_away_team_id": fx["away_team_id"],
                "form_history_source": "STRIKERAPI_2026_LEAGUE_FINALS_PLUS_OPENFOOTBALL_CC0_2025_26",
                "form_history_matches_before_fixture": len(hist),
                "home_history_matches": sum(1 for r in hist if r["league"] == league and (r["home_key"] == fx["home_key"] or r["away_key"] == fx["home_key"])),
                "away_history_matches": sum(1 for r in hist if r["league"] == league and (r["home_key"] == fx["away_key"] or r["away_key"] == fx["away_key"])),
                "history_freshness": freshness,
                "confirmed_lineups": "UNKNOWN_NOT_INCLUDED",
                "injuries_suspensions": "UNKNOWN_NOT_INCLUDED",
                "bookmaker_odds": "UNKNOWN_NOT_INCLUDED",
                "referee_cards": "UNKNOWN_NOT_INCLUDED",
                "same_day_history": "EXCLUDED",
                "source_series_separation": "FORM_GOALS_ONLY; NO_XG_OR_PITCHAPI_OR_ESPN_OR_OPEN_MATCHDAY",
                "input_cutoff_policy": "ALL_SOURCE_SNAPSHOTS_RETRIEVED_BEFORE_INPUT_CUTOFF",
            },
        }
        try:
            record = lock_forecast(payload, now=now, root=lock_root)
        except FileExistsError:
            skipped["DUPLICATE_LOCAL_FORECAST_ID"] += 1
            continue
        unhashed = dict(record)
        unhashed.pop("record_sha256", None)
        created.append({"lock": record, "canonical_json": canonical(unhashed).decode("utf-8")})
    return created, skipped


def collect(api_key: str, openfootball_csv: Path, out: Path, *, max_credits: int = 11,
            reserve_credits: int = 30, horizon_hours: int = 168, caller=post) -> dict:
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    if not 1 <= horizon_hours <= 168:
        raise ValueError("horizon_hours must be between 1 and 168")
    if max_credits < 11 or reserve_credits < 0:
        raise ValueError("budget must allow one status call plus five list_games calls")
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    openfootball = openfootball_payloads(openfootball_csv)
    snapshots = []
    errors = []
    remaining = None
    spent = 0
    status_payload, status_code, status_headers = caller("get_data_status", {}, api_key)
    status_snapshot = make_snapshot("get_data_status", None, "all_datasets", {}, status_payload, status_code, status_headers)
    snapshots.append(status_snapshot)
    spent += COSTS["get_data_status"]
    reported_remaining = credits_remaining(status_headers)
    remaining = None if reported_remaining is None else max(0, reported_remaining - COSTS["get_data_status"])
    if remaining is None:
        summary = {"schema": "strikerapi-openfootball-form-locks-v1", "status": "STOPPED_CREDIT_HEADER_MISSING",
                   "credits_spent": spent, "credits_remaining": None, "locks_created": 0}
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return summary
    if remaining < (5 * COSTS["list_games"] + reserve_credits):
        summary = {"schema": "strikerapi-openfootball-form-locks-v1", "status": "STOPPED_RESERVE_PROTECTED",
                   "credits_spent": spent, "credits_remaining": remaining,
                   "required_remaining_for_run": 5 * COSTS["list_games"] + reserve_credits,
                   "locks_created": 0}
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return summary

    api_payloads = {}
    for league, slug in LEAGUES.items():
        params = {
            "league": slug, "season": 2026, "stage": "league",
            "from": "2026-07-01",
            "to": (now + timedelta(hours=horizon_hours)).date().isoformat(),
            "limit": 200,
        }
        if remaining is None or remaining - COSTS["list_games"] < reserve_credits:
            raise RuntimeError("PIT_RESERVE_PROTECTED_DURING_FIXTURE_COLLECTION")
        payload, status_code, headers = caller("list_games", params, api_key)
        if status_code != 200:
            raise RuntimeError(f"list_games HTTP_{status_code} for {league}")
        after = credits_remaining(headers)
        if after is None:
            raise RuntimeError("CREDIT_HEADER_MISSING_AFTER_LIST_GAMES")
        if after > remaining:
            raise RuntimeError("UNEXPECTED_CREDIT_BALANCE_INCREASE")
        # Provider headers may repeat a cached balance; decrement documented cost locally.
        remaining = min(after, remaining - COSTS["list_games"])
        spent += COSTS["list_games"]
        identity = f"2026_{slug}_all"
        snapshot = make_snapshot("list_games", league, identity, params, payload, status_code, headers)
        snapshots.append(snapshot)
        data = extract_data(payload)
        if data.get("next_offset") is not None:
            raise RuntimeError(f"PAGINATION_REQUIRED_{league}")
        if not isinstance(data.get("games"), list):
            raise RuntimeError(f"GAMES_ARRAY_MISSING_{league}")
        if not any(str(g.get("status", "")).casefold() == "final" for g in data["games"] if isinstance(g, dict)):
            raise RuntimeError(f"FINAL_RESULTS_MISSING_{league}")
        api_payloads[league] = payload

    for league, results in openfootball.items():
        snapshots.append(make_openfootball_snapshot(league, results))

    # The cutoff is after every source snapshot; no source retrieved after it is eligible.
    snapshot_times = {
        (s["league"], s["identity"]): parse_utc(s["retrieved_at_utc"])
        for s in snapshots if s["endpoint"] != "get_data_status"
    }
    snapshot_ids = {}
    for league, slug in LEAGUES.items():
        striker_snap = next(s for s in snapshots if s["endpoint"] == "list_games" and s["league"] == league)
        ms = int(parse_utc(striker_snap["retrieved_at_utc"]).timestamp() * 1000)
        ids = [f"strikerapi_list_games:{striker_snap['identity']}:{ms}:{striker_snap['payload_sha256']}"]
        open_snap = next(s for s in snapshots if s["endpoint"] == "openfootball_results" and s["league"] == league)
        ms = int(parse_utc(open_snap["retrieved_at_utc"]).timestamp() * 1000)
        ids.append(f"openfootball_results:{OPENFOOTBALL_IDENTITY}:{ms}:{open_snap['payload_sha256']}")
        snapshot_ids[league] = ids

    lock_now = datetime.now(timezone.utc)
    lock_root = out / "forecast_locks"
    all_locks = []
    skipped_by_league = {}
    fixtures_by_league = {}
    for league in LEAGUES:
        fixtures = scheduled_games(api_payloads[league], league, lock_now, horizon_hours)
        fixtures_by_league[league] = len(fixtures)
        history = build_history(openfootball[league], api_payloads[league], league)
        times = [
            snapshot_times[(league, f"2026_{LEAGUES[league]}_all")],
            parse_utc(next(s for s in snapshots if s["endpoint"] == "openfootball_results" and s["league"] == league)["retrieved_at_utc"]),
        ]
        created, skipped = create_locks_for_league(
            league, fixtures, history, snapshot_ids[league], times, lock_now, lock_root
        )
        all_locks.extend(created)
        skipped_by_league[league] = dict(skipped)

    # Large multi-snapshot posts returned HTTP 503; separate idempotent posts isolate retries.
    # Send each source snapshot as a small independent OIDC request. This keeps
    # Supabase edge/PostgREST request and response bodies bounded; inserts are
    # idempotent, so retrying a partial batch is safe.
    for index, snapshot in enumerate(snapshots):
        one = {"schema": "strikerapi-private-snapshots-v1", "snapshots": [
            {k: v for k, v in snapshot.items() if k != "credits_remaining"}
        ]}
        league_slug = (snapshot.get("league") or "all").lower().replace(" ", "_")
        filename = f"snapshot_ingest_{index:02d}_{snapshot['endpoint']}_{league_slug}.json"
        (out / filename).write_text(json.dumps(one, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    lock_payload = {"schema": "form-forecast-locks-v1", "locks": all_locks}
    (out / "locks_payload.json").write_text(json.dumps(lock_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    summary = {
        "schema": "strikerapi-openfootball-form-locks-v1",
        "status": "READY",
        "season": 2026,
        "horizon_hours": horizon_hours,
        "estimated_credits_spent": spent,
        "credits_remaining": remaining,
        "reserve_credits": reserve_credits,
        "snapshots_prepared": len(snapshots),
        "fixtures_in_horizon_by_league": fixtures_by_league,
        "locks_created_by_league": dict(Counter(x["lock"]["league"] for x in all_locks)),
        "locks_created": len(all_locks),
        "skipped_by_league": skipped_by_league,
        "model_version": MODEL_VERSION,
        "model_scope": MODEL_SCOPE,
        "xg_harman50": "NULL_NOT_INCLUDED",
        "raw_payloads_private": True,
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--openfootball-csv", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-credits", type=int, default=11)
    parser.add_argument("--reserve-credits", type=int, default=30)
    parser.add_argument("--horizon-hours", type=int, default=168)
    args = parser.parse_args()
    result = collect(os.environ.get("STRIKERAPI_API_KEY", ""), Path(args.openfootball_csv),
                     Path(args.out), max_credits=args.max_credits,
                     reserve_credits=args.reserve_credits, horizon_hours=args.horizon_hours)
    if result["status"] != "READY":
        raise SystemExit(0)


if __name__ == "__main__":
    main()
