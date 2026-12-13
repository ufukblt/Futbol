#!/usr/bin/env python3
"""Collect the CC BY 4.0 XG Mind lagged archive and build point-in-time team xG priors.

This is a historical/lagged xG feed, not a live match feed. The public archive
states a 30-day distribution lag. Every feature is source-specific, uses only
matches dated before the target fixture, and requires the archive snapshot to
have been retrieved before kickoff. Unknown team identities remain unmatched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SOURCE_URL = (
    "https://raw.githubusercontent.com/ddzyx/xgmind-football-xg-dataset/"
    "main/data/european_football_xg_matches.csv"
)
README_URL = "https://github.com/ddzyx/xgmind-football-xg-dataset"
LICENSE = "CC BY 4.0"
SOURCE_ID = "xgmind_public_archive"
LEAGUES = {
    ("Premier League", "England"): "Premier League",
    ("La Liga", "Spain"): "La Liga",
    ("Bundesliga", "Germany"): "Bundesliga",
    ("Serie A", "Italy"): "Serie A",
    ("Ligue 1", "France"): "Ligue 1",
}
REQUIRED = {
    "match_id", "match_date", "league", "country", "home_team", "away_team",
    "home_score", "away_score", "xg_home", "xg_away",
}


def utc_now():
    return datetime.now(timezone.utc)


def parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def norm(value: str) -> str:
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return "".join(c.lower() for c in value if c.isalnum())


def number_or_none(value, field):
    if value in ("", None):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric field {field}: {value!r}") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"invalid non-negative finite field {field}: {value!r}")
    return number


def fetch_bytes(url=SOURCE_URL, timeout=45):
    request = Request(url, headers={"User-Agent": "FutbolModel-XGMind-CCBY4/1.0"})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from XG Mind archive")
        return response.read()


def parse_archive(payload: bytes, retrieved_at: datetime | None = None):
    retrieved_at = (retrieved_at or utc_now()).astimezone(timezone.utc)
    sha256 = hashlib.sha256(payload).hexdigest()
    reader = csv.DictReader(payload.decode("utf-8-sig").splitlines())
    missing = REQUIRED - set(reader.fieldnames or [])
    if missing:
        raise ValueError("XG Mind archive missing columns: " + ",".join(sorted(missing)))

    rows, seen_ids = [], set()
    for source_row in reader:
        league = LEAGUES.get((source_row.get("league"), source_row.get("country")))
        if not league:
            continue
        match_id = (source_row.get("match_id") or "").strip()
        if not match_id:
            raise ValueError("XG Mind match_id is blank")
        if match_id in seen_ids:
            raise ValueError(f"duplicate XG Mind match_id: {match_id}")
        seen_ids.add(match_id)
        day = date.fromisoformat((source_row.get("match_date") or "")[:10])
        if day > retrieved_at.date():
            raise ValueError(f"future match date in XG Mind archive: {day}")
        home, away = (source_row.get("home_team") or "").strip(), (source_row.get("away_team") or "").strip()
        if not home or not away or norm(home) == norm(away):
            raise ValueError(f"invalid team identity for XG Mind match {match_id}")
        xgh = number_or_none(source_row.get("xg_home"), "xg_home")
        xga = number_or_none(source_row.get("xg_away"), "xg_away")
        rows.append({
            "source": SOURCE_ID, "license": LICENSE, "source_url": SOURCE_URL,
            "source_match_id": match_id, "match_date": day.isoformat(),
            "league": league, "country": source_row["country"],
            "home_team_source": home, "away_team_source": away,
            "home_score": source_row.get("home_score", ""),
            "away_score": source_row.get("away_score", ""),
            "xg_home": "" if xgh is None else f"{xgh:.6f}",
            "xg_away": "" if xga is None else f"{xga:.6f}",
            "xg_status": "VALID" if xgh is not None and xga is not None else "MISSING",
            "snapshot_retrieved_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
            "source_sha256": sha256,
        })

    if not rows:
        raise ValueError("XG Mind archive contains no rows for the five target leagues")

    by_league = {}
    for league in LEAGUES.values():
        subset = [r for r in rows if r["league"] == league]
        valid = [r for r in subset if r["xg_status"] == "VALID"]
        dates = [r["match_date"] for r in subset]
        latest = max(dates) if dates else None
        lag_days = (retrieved_at.date() - date.fromisoformat(latest)).days if latest else None
        avg_home = sum(float(r["xg_home"]) for r in valid) / len(valid) if valid else None
        avg_away = sum(float(r["xg_away"]) for r in valid) / len(valid) if valid else None
        by_league[league] = {
            "rows": len(subset), "valid_xg_rows": len(valid),
            "missing_xg_rows": len(subset) - len(valid),
            "first_match_date": min(dates) if dates else None,
            "latest_match_date": latest, "latest_match_age_days": lag_days,
            "avg_xg_home": None if avg_home is None else round(avg_home, 6),
            "avg_xg_away": None if avg_away is None else round(avg_away, 6),
        }

    latest_all = max(r["match_date"] for r in rows)
    lag_days = (retrieved_at.date() - date.fromisoformat(latest_all)).days
    # The upstream README advertises a 30-day lag. A materially shorter lag is
    # not silently accepted: it is flagged for a source-policy review.
    lag_policy = "EXPECTED_30_DAY_LAG" if lag_days >= 27 else "LAG_POLICY_REVIEW"
    manifest = {
        "schema": "xgmind-lagged-xg-snapshot-v1",
        "source": SOURCE_ID, "source_url": SOURCE_URL, "source_readme": README_URL,
        "license": LICENSE, "attribution": "XG Mind — https://xgmind.com/",
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "source_sha256": sha256, "source_bytes": len(payload),
        "five_league_rows": len(rows),
        "valid_xg_rows": sum(1 for r in rows if r["xg_status"] == "VALID"),
        "missing_xg_rows": sum(1 for r in rows if r["xg_status"] != "VALID"),
        "first_match_date": min(r["match_date"] for r in rows),
        "latest_match_date": latest_all, "latest_match_age_days": lag_days,
        "lag_policy_status": lag_policy,
        "by_league": by_league,
        "model_use_note": (
            "Lagged historical xG only. Not live/current-match xG. Use only when "
            "retrieved_at_utc is before target kickoff and source match_date is "
            "strictly before target kickoff. Do not merge provider values."
        ),
    }
    return rows, manifest


def build_alias_index(registry, league):
    """Resolve only exact normalized aliases already present in the trusted registry."""
    candidates = defaultdict(set)
    sources = registry.get("aliases", {}).get(league, {})
    for mapping in sources.values():
        for alias, canonical in mapping.items():
            candidates[norm(alias)].add(norm(canonical))
    for values in sources.values():
        for canonical in values.values():
            candidates[norm(canonical)].add(norm(canonical))
    return {key: next(iter(values)) if len(values) == 1 else None
            for key, values in candidates.items()}


def build_team_priors(rows, manifest, fixtures, registry, lookback=10,
                      min_history=2, max_xg_age_days=45):
    snapshot_at = parse_utc(manifest["retrieved_at_utc"])
    lag_policy_ok = manifest.get("lag_policy_status") == "EXPECTED_30_DAY_LAG"
    alias_indexes = {league: build_alias_index(registry, league) for league in LEAGUES.values()}
    team_history = defaultdict(list)
    unmatched = 0
    for row in rows:
        if row["xg_status"] != "VALID":
            continue
        league = row["league"]
        aliases = alias_indexes[league]
        home_id = aliases.get(norm(row["home_team_source"]))
        away_id = aliases.get(norm(row["away_team_source"]))
        if not home_id or not away_id or home_id == away_id:
            unmatched += 1
            continue
        day = date.fromisoformat(row["match_date"])
        team_history[(league, home_id)].append((day, float(row["xg_home"]), float(row["xg_away"])))
        team_history[(league, away_id)].append((day, float(row["xg_away"]), float(row["xg_home"])))

    for history in team_history.values():
        history.sort(key=lambda x: x[0])

    output = []
    for fixture in fixtures:
        league = fixture.get("league", "")
        kickoff = parse_utc(fixture.get("kickoff_utc", ""))
        home_id = str(fixture.get("home_team_id", "")).split(":", 1)[-1]
        away_id = str(fixture.get("away_team_id", "")).split(":", 1)[-1]
        base = {
            "fixture_id": fixture.get("canonical_match_id") or fixture.get("match_key", ""),
            "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
            "league": league, "home_team_id": fixture.get("home_team_id", ""),
            "away_team_id": fixture.get("away_team_id", ""),
            "home_team": fixture.get("home_team") or fixture.get("home") or "",
            "away_team": fixture.get("away_team") or fixture.get("away") or "",
            "xg_source": SOURCE_ID, "snapshot_retrieved_utc": manifest["retrieved_at_utc"],
            "input_cutoff_utc": manifest["retrieved_at_utc"],
            "source_sha256": manifest["source_sha256"], "xg_license": LICENSE,
            "source_event_id": fixture.get("espn_event_id", ""),
            "fixture_source_sha256": fixture.get("primary_snapshot_sha256", ""),
            "fixture_source_retrieved_at_utc": fixture.get("primary_retrieved_at_utc", ""),
        }
        if snapshot_at >= kickoff:
            output.append({**base, "eligibility": "SNAPSHOT_NOT_PRE_KICKOFF"})
            continue
        if not lag_policy_ok:
            output.append({**base, "eligibility": "LAG_POLICY_REVIEW"})
            continue
        if league not in alias_indexes or not home_id or not away_id or home_id == away_id:
            output.append({**base, "eligibility": "INVALID_FIXTURE_IDENTITY"})
            continue

        def team_stats(team_id):
            prior = [(d, gf, ga) for d, gf, ga in team_history.get((league, team_id), [])
                     if d < kickoff.date()]
            recent = prior[-lookback:]
            if not recent:
                return None, None, 0, None, None
            latest = recent[-1][0]
            age = (kickoff.date() - latest).days
            if len(recent) < min_history or age > max_xg_age_days:
                return None, None, len(recent), latest.isoformat(), age
            return (sum(x[1] for x in recent) / len(recent),
                    sum(x[2] for x in recent) / len(recent),
                    len(recent), latest.isoformat(), age)

        h_for, h_against, h_n, h_latest, h_age = team_stats(home_id)
        a_for, a_against, a_n, a_latest, a_age = team_stats(away_id)
        eligible = all(v is not None for v in (h_for, h_against, a_for, a_against))
        output.append({
            **base,
            "home_prior_xg_for_avg10": "" if h_for is None else f"{h_for:.6f}",
            "home_prior_xg_against_avg10": "" if h_against is None else f"{h_against:.6f}",
            "away_prior_xg_for_avg10": "" if a_for is None else f"{a_for:.6f}",
            "away_prior_xg_against_avg10": "" if a_against is None else f"{a_against:.6f}",
            "home_prior_valid_matches": h_n, "away_prior_valid_matches": a_n,
            "home_latest_xg_match_date": h_latest or "", "away_latest_xg_match_date": a_latest or "",
            "home_xg_age_days": "" if h_age is None else h_age,
            "away_xg_age_days": "" if a_age is None else a_age,
            "eligibility": "ELIGIBLE_LAGGED_XG" if eligible else "INSUFFICIENT_OR_STALE_XG",
        })
    return output, unmatched


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        # Rows can have different keys: ineligible fixtures intentionally omit
        # numeric features. Preserve the union so later eligible rows are not
        # silently truncated when the first row is ineligible.
        fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(out_dir, fixtures_path=None, aliases_path=None, payload=None, retrieved_at=None):
    out_dir = Path(out_dir)
    payload = payload if payload is not None else fetch_bytes()
    rows, manifest = parse_archive(payload, retrieved_at)
    write_csv(out_dir / "matches.csv", rows)
    if fixtures_path:
        with open(fixtures_path, encoding="utf-8-sig", newline="") as handle:
            fixtures = list(csv.DictReader(handle))
        aliases_path = Path(aliases_path or ROOT / "team_alias_registry_v64.json")
        registry = json.loads(aliases_path.read_text(encoding="utf-8"))
        priors, unmatched = build_team_priors(rows, manifest, fixtures, registry)
        write_csv(out_dir / "prior_features.csv", priors)
        manifest["fixture_count"] = len(fixtures)
        manifest["prior_feature_eligible_fixtures"] = sum(
            r.get("eligibility") == "ELIGIBLE_LAGGED_XG" for r in priors
        )
        manifest["unmatched_source_match_team_pairs"] = unmatched
        manifest["prior_feature_eligibility_counts"] = {
            status: sum(r.get("eligibility") == status for r in priors)
            for status in sorted({r.get("eligibility", "") for r in priors})
        }
        manifest["prior_feature_columns"] = list(
            dict.fromkeys(key for row in priors for key in row)
        )
        manifest["prior_feature_numeric_rows"] = sum(
            r.get("eligibility") == "ELIGIBLE_LAGGED_XG" for r in priors
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--fixtures")
    parser.add_argument("--aliases", default=str(ROOT / "team_alias_registry_v64.json"))
    args = parser.parse_args()
    manifest = run(args.out, args.fixtures, args.aliases)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
