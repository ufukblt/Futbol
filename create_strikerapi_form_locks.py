#!/usr/bin/env python3
"""Create rights-cleared Form-only locks from StrikerAPI and OpenFootball CC0.

No Open-Matchday, ESPN, PitchAPI, XGMind or 11footy rows are consumed.
Current-season results and fixtures must have private, hash-addressed
StrikerAPI snapshots. Historical scores must be the pinned OpenFootball CC0
cohort. Same-day results are excluded from every target fixture.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from forecast_locker import canonical, lock_forecast
from offline_model_engine import predict

LEAGUE_SLUGS = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
MODEL_VERSION = "form-v2-strikerapi-openfootball-cc0"
MODEL_SCOPE = "FORM_ONLY_STRIKERAPI_OPENFOOTBALL_CC0_RIGHTS_CLEARED"
MAX_OLD_SEASON_DATE = date(2026, 6, 30)

# Exact, reviewed variants only. Unknown variants are not fuzzy-matched.
ALIASES = {
    "Premier League": {
        "man city": "manchester city", "manchester city": "manchester city",
        "man utd": "manchester united", "man united": "manchester united",
        "manchester utd": "manchester united", "manchester united": "manchester united",
        "spurs": "tottenham hotspur", "tottenham": "tottenham hotspur",
        "tottenham hotspur": "tottenham hotspur",
        "wolves": "wolverhampton wanderers", "wolverhampton": "wolverhampton wanderers",
        "west ham": "west ham united", "newcastle": "newcastle united",
        "brighton": "brighton and hove albion", "brighton hove albion": "brighton and hove albion",
        "bournemouth": "afc bournemouth", "forest": "nottingham forest",
        "nottm forest": "nottingham forest", "leeds": "leeds united",
        "leicester": "leicester city",
    },
    "La Liga": {
        "atletico": "atletico de madrid", "atletico madrid": "atletico de madrid",
        "atletico de madrid": "atletico de madrid", "celta": "celta de vigo",
        "celta vigo": "celta de vigo", "celta de vigo": "celta de vigo",
        "alaves": "deportivo alaves", "espanyol": "rcd espanyol",
        "betis": "real betis balompie", "real betis": "real betis balompie",
        "athletic": "athletic club", "athletic bilbao": "athletic club",
        "barcelona": "barcelona", "fc barcelona": "barcelona",
        "real madrid": "real madrid", "real madrid cf": "real madrid",
    },
    "Bundesliga": {
        "bayern": "bayern munchen", "bayern munich": "bayern munchen",
        "fc bayern munich": "bayern munchen", "bayern munchen": "bayern munchen",
        "leverkusen": "bayer leverkusen", "bayer 04 leverkusen": "bayer leverkusen",
        "hoffenheim": "tsg hoffenheim", "1899 hoffenheim": "tsg hoffenheim",
        "mainz": "1 fsv mainz 05", "mainz 05": "1 fsv mainz 05",
        "union berlin": "1 fc union berlin", "cologne": "1 fc koln",
        "koln": "1 fc koln", "freiburg": "sc freiburg",
        "werder bremen": "werder bremen", "hamburg": "hamburger sv",
        "st pauli": "fc st pauli", "augsburg": "fc augsburg",
        "stuttgart": "vfb stuttgart", "leipzig": "rb leipzig",
        "dortmund": "borussia dortmund", "frankfurt": "eintracht frankfurt",
        "gladbach": "borussia monchengladbach",
    },
    "Serie A": {
        "inter": "internazionale", "inter milan": "internazionale",
        "fc internazionale milano": "internazionale", "milan": "ac milan",
        "roma": "as roma", "lazio": "ss lazio", "napoli": "ssc napoli",
        "juve": "juventus", "juventus": "juventus",
        "fiorentina": "acf fiorentina", "atalanta": "atalanta bc",
        "bologna": "bologna fc", "torino": "torino fc",
        "genoa": "genoa cfc", "cagliari": "cagliari calcio",
        "udinese": "udinese calcio", "verona": "hellas verona",
        "lecce": "us lecce", "empoli": "empoli fc",
        "parma": "parma calcio 1913", "como": "como 1907",
        "sassuolo": "us sassuolo",
    },
    "Ligue 1": {
        "psg": "paris saint germain", "paris sg": "paris saint germain",
        "paris saint-germain": "paris saint germain",
        "marseille": "olympique marseille", "lyon": "olympique lyonnais",
        "lille": "lille osc", "monaco": "as monaco",
        "rennes": "stade rennais", "nice": "ogc nice", "lens": "rc lens",
        "brest": "stade brestois 29", "nantes": "fc nantes",
        "strasbourg": "rc strasbourg", "montpellier": "montpellier hsc",
        "toulouse": "toulouse fc", "lorient": "fc lorient",
        "metz": "fc metz", "angers": "angers sco",
        "auxerre": "aj auxerre", "reims": "stade de reims",
        "clermont": "clermont foot", "le havre": "le havre ac",
    },
}


def normalize_team(league: str, name: str) -> str:
    value = unicodedata.normalize("NFKD", str(name or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.casefold().replace("&", " and ")
    key = re.sub(r"[^a-z0-9]+", " ", value).strip()
    return ALIASES.get(league, {}).get(key, key)


def parse_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    return dt.astimezone(timezone.utc)


def parse_date(value: str) -> date:
    return date.fromisoformat(str(value)[:10])


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_history(openfootball_csv: Path, strikerapi_results_csv: Path) -> list[dict]:
    history = []
    for row in read_csv(openfootball_csv):
        if row.get("source") != "OpenFootball":
            raise ValueError("OpenFootball history contains a non-OpenFootball source row")
        match_date = parse_date(row["date"])
        if match_date > MAX_OLD_SEASON_DATE:
            raise ValueError("OpenFootball history extends beyond 2025/26")
        league = row["league"]
        if league not in LEAGUE_SLUGS:
            raise ValueError(f"Unknown OpenFootball league: {league}")
        history.append({
            "date": match_date, "league": league,
            "home": row["home"], "away": row["away"],
            "home_key": normalize_team(league, row["home"]),
            "away_key": normalize_team(league, row["away"]),
            "hg": int(row["home_goals"]), "ag": int(row["away_goals"]),
            "source": "OpenFootball_CC0",
        })
    for row in read_csv(strikerapi_results_csv):
        if row.get("status") != "final":
            continue
        league = row["league"]
        if league not in LEAGUE_SLUGS:
            raise ValueError(f"Unknown StrikerAPI league: {league}")
        kickoff = parse_utc(row["kickoff_utc"])
        history.append({
            "date": kickoff.date(), "league": league,
            "home": row["home"], "away": row["away"],
            "home_key": normalize_team(league, row["home"]),
            "away_key": normalize_team(league, row["away"]),
            "hg": int(row["home_goals"]), "ag": int(row["away_goals"]),
            "source": "StrikerAPI_2026_27",
            "source_snapshot_id": row["source_snapshot_id"],
        })
    keys = [(r["league"], r["date"], r["home_key"], r["away_key"]) for r in history]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate league/date/home/away result identity across approved sources")
    return history


def team_freshness(history, league, home_key, away_key, target_day, max_age_days):
    sides = {}
    for side, key in (("home", home_key), ("away", away_key)):
        played = [r for r in history if r["league"] == league and r["date"] < target_day and
                  (r["home_key"] == key or r["away_key"] == key)]
        played.sort(key=lambda r: r["date"], reverse=True)
        if len(played) < 5:
            sides[side] = {"matches": len(played), "fresh": False, "reason": "LESS_THAN_5_PRIOR_MATCHES"}
            continue
        age = (target_day - played[0]["date"]).days
        sides[side] = {"matches": len(played), "last_match_date": played[0]["date"].isoformat(),
                       "age_days_at_kickoff": age, "fresh": 0 <= age <= max_age_days,
                       "reason": None if 0 <= age <= max_age_days else "STALE_LAST_MATCH"}
    return {"fresh": sides["home"]["fresh"] and sides["away"]["fresh"], "teams": sides}


def source_id_from_summary(summary, league, status):
    slug = LEAGUE_SLUGS[league]
    identity = f"2026_{slug}_{status}"
    found = [s for s in summary.get("source_snapshots", [])
             if s.get("endpoint") == "list_games" and s.get("identity") == identity and s.get("league") == league]
    if len(found) != 1:
        raise ValueError(f"Missing or duplicate StrikerAPI {status} snapshot for {league}")
    snap = found[0]
    retrieved = parse_utc(snap["retrieved_at_utc"])
    timestamp_ms = int(retrieved.timestamp() * 1000)
    digest = str(snap.get("payload_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"Invalid StrikerAPI {status} snapshot hash for {league}")
    return f"strikerapi_list_games:{identity}:{timestamp_ms}:{digest}", retrieved


def create_locks(results_csv: Path, fixtures_csv: Path, openfootball_csv: Path,
                 strikerapi_summary_path: Path, openfootball_private_manifest_path: Path,
                 lock_root: Path, batch_out: Path, max_history_age_days=14,
                 max_locks=200, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    if max_history_age_days < 1 or max_locks < 1 or max_locks > 200:
        raise ValueError("Invalid history freshness or lock batch limit")

    striker_summary = json.loads(strikerapi_summary_path.read_text(encoding="utf-8"))
    if (striker_summary.get("uses_open_matchday") is not False or
        striker_summary.get("uses_espn") is not False or
        striker_summary.get("uses_pitchapi") is not False or
        striker_summary.get("uses_xg_provider") is not False):
        raise ValueError("StrikerAPI summary must explicitly exclude unapproved sources and xG providers")
    open_manifest = json.loads(openfootball_private_manifest_path.read_text(encoding="utf-8"))
    if open_manifest.get("license") != "CC0-1.0" or open_manifest.get("identity") != "2014_15_to_2025_26":
        raise ValueError("Pinned OpenFootball CC0 manifest required")
    csv_sha = hashlib.sha256(openfootball_csv.read_bytes()).hexdigest()
    if csv_sha != open_manifest.get("csv_sha256"):
        raise ValueError("OpenFootball CSV does not match private snapshot manifest")
    openfootball_by_league = {s["league"]: s for s in open_manifest.get("snapshots", [])}

    fixtures = read_csv(fixtures_csv)
    results_by_league = defaultdict(int)
    for row in history:
        if row["source"] == "StrikerAPI_2026_27":
            results_by_league[row["league"]] += 1

    source_refs = {}
    source_times = {}
    for league in LEAGUE_SLUGS:
        final_id, final_time = source_id_from_summary(striker_summary, league, "final")
        scheduled_id, scheduled_time = source_id_from_summary(striker_summary, league, "scheduled")
        open_info = openfootball_by_league.get(league)
        if not open_info or not re.search(r":[0-9a-f]{64}$", str(open_info.get("source_snapshot_id", ""))):
            raise ValueError(f"Missing hash-addressed OpenFootball snapshot for {league}")
        open_time = parse_utc(open_manifest["retrieved_at_utc"])
        source_refs[league] = [final_id, scheduled_id, open_info["source_snapshot_id"]]
        source_times[league] = [final_time, scheduled_time, open_time]

    history = load_history(openfootball_csv, results_csv)
    expected_final_ids = {league: refs[0] for league, refs in source_refs.items()}
    for row in history:
        if row["source"] == "StrikerAPI_2026_27" and row.get("source_snapshot_id") != expected_final_ids[row["league"]]:
            raise ValueError("StrikerAPI result row does not reference its verified final-results snapshot")

    created, skipped = [], []
    seen_ids = set()
    fixtures.sort(key=lambda r: (r["league"], r["kickoff_utc"], r["game_id"]))
    for fixture in fixtures:
        league = fixture["league"]
        if league not in LEAGUE_SLUGS:
            skipped.append({"game_id": fixture.get("game_id"), "reason": "UNKNOWN_LEAGUE"})
            continue
        try:
            kickoff = parse_utc(fixture["kickoff_utc"])
            target_day = kickoff.date()
            home, away = fixture["home"], fixture["away"]
            hk, ak = normalize_team(league, home), normalize_team(league, away)
            if not fixture.get("game_id") or not fixture.get("home_team_id") or not fixture.get("away_team_id"):
                raise ValueError("missing provider game/team identity")
            if kickoff <= now:
                raise ValueError("kickoff is not in the future")
            if hk == ak:
                raise ValueError("home and away normalized to same team")
            cutoff = max(source_times[league])
            if cutoff >= kickoff or cutoff > now:
                raise ValueError("source snapshot is not strictly pre-kickoff")
            if fixture.get("source_snapshot_id") != source_refs[league][1]:
                raise ValueError("fixture row does not reference the expected scheduled snapshot")
            prior_history = [r for r in history if r["date"] < target_day]
            freshness = team_freshness(prior_history, league, hk, ak, target_day, max_history_age_days)
            if not freshness["fresh"]:
                raise ValueError("STALE_OR_MISSING_TEAM_HISTORY")
            form = predict(prior_history, league, hk, ak, "form")
            if form is None:
                raise ValueError("INSUFFICIENT_VERIFIED_FORM_HISTORY")
            slug = LEAGUE_SLUGS[league]
            forecast_id = f"strikerapi-2026-{slug}-{fixture['game_id']}"
            if forecast_id in seen_ids:
                raise ValueError("DUPLICATE_PROVIDER_GAME_ID")
            seen_ids.add(forecast_id)
            payload = {
                "forecast_id": forecast_id,
                "created_at_utc": now.isoformat(),
                "kickoff_utc": kickoff.isoformat(),
                "input_cutoff_utc": cutoff.isoformat(),
                "league": league,
                "home": home,
                "away": away,
                "source_event_id": f"strikerapi-2026:{fixture['game_id']}",
                "model_version": MODEL_VERSION,
                "source_snapshot_ids": source_refs[league],
                "predictions": {"form": form, "xg": None, "harman50": None},
                "data_quality": {
                    "model_scope": MODEL_SCOPE,
                    "same_day_history_excluded": True,
                    "form_history_source": "OPENFOOTBALL_CC0_2014_15_TO_2025_26_PLUS_STRIKERAPI_2026_27_FINAL_RESULTS",
                    "form_history_max_age_days": max_history_age_days,
                    "team_history_freshness": freshness,
                    "confirmed_lineups": "NOT_AVAILABLE",
                    "probable_lineups": "NOT_AVAILABLE",
                    "injuries_suspensions": "NOT_AVAILABLE",
                    "bookmaker_odds": "NOT_AVAILABLE",
                    "referee_cards": "NOT_AVAILABLE",
                    "xg": "NOT_AVAILABLE",
                    "xg_source": "NOT_USED",
                    "source_rights": "STRIKERAPI_PROVIDER_TERMS_PLUS_OPENFOOTBALL_CC0",
                    "raw_provider_payloads_private": True,
                    "open_matchday_used": False,
                    "espn_used": False,
                    "pitchapi_used": False,
                    "xg_provider_used": False,
                    "strikerapi_results_count_for_league": results_by_league[league],
                    "provider_home_team_id": fixture["home_team_id"],
                    "provider_away_team_id": fixture["away_team_id"],
                },
            }
            record = lock_forecast(payload, now=now, root=lock_root)
            created.append(record)
        except FileExistsError:
            skipped.append({"game_id": fixture.get("game_id"), "reason": "ALREADY_LOCKED"})
        except (KeyError, TypeError, ValueError) as exc:
            skipped.append({"game_id": fixture.get("game_id"), "reason": str(exc)})

        if len(created) >= max_locks:
            break

    wrappers = []
    for record in created:
        unhashed = dict(record)
        unhashed.pop("record_sha256", None)
        wrappers.append({"lock": record, "canonical_json": canonical(unhashed).decode("utf-8")})
    batch = {"schema": "form-forecast-locks-v1", "locks": wrappers}
    batch_out.parent.mkdir(parents=True, exist_ok=True)
    batch_out.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf-8")
    lock_root.mkdir(parents=True, exist_ok=True)
    latest = {
        "status": "OK" if created else "NO_ELIGIBLE_FIXTURES",
        "created": len(created), "skipped": len(skipped),
        "created_records": [{"forecast_id": r["forecast_id"], "source_event_id": r["source_event_id"],
                             "league": r["league"], "kickoff_utc": r["kickoff_utc"],
                             "record_sha256": r["record_sha256"]} for r in created],
        "skipped_records": skipped,
        "model_version": MODEL_VERSION,
        "model_scope": MODEL_SCOPE,
        "source_rights_cleared": True,
        "history_source": "OpenFootball CC0 + StrikerAPI current-season results",
    }
    (lock_root / "rights_cleared_latest_run.json").write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(latest, ensure_ascii=False))
    return latest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-csv", required=True)
    parser.add_argument("--fixtures-csv", required=True)
    parser.add_argument("--openfootball-csv", required=True)
    parser.add_argument("--strikerapi-summary", required=True)
    parser.add_argument("--openfootball-private-manifest", required=True)
    parser.add_argument("--lock-root", required=True)
    parser.add_argument("--batch-out", required=True)
    parser.add_argument("--max-history-age-days", type=int, default=14)
    parser.add_argument("--max-locks", type=int, default=200)
    args = parser.parse_args()
    create_locks(
        Path(args.results_csv), Path(args.fixtures_csv), Path(args.openfootball_csv),
        Path(args.strikerapi_summary), Path(args.openfootball_private_manifest),
        Path(args.lock_root), Path(args.batch_out),
        max_history_age_days=args.max_history_age_days, max_locks=args.max_locks,
    )


if __name__ == "__main__":
    main()
