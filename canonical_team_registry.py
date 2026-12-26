#!/usr/bin/env python3
"""Provider-independent, season-aware canonical football team identity registry.

Exact, evidence-backed resolution only. No fuzzy matching. Provider IDs are
not treated as provider-independent canonical team IDs.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, re, sys, unicodedata
from pathlib import Path
from typing import Any, Iterable

VERIFIED = "VERIFIED"
UNVERIFIED = "UNVERIFIED"
MISSING = "MISSING"
VALID_STATUSES = {VERIFIED, UNVERIFIED, MISSING}

def normalize_alias(value: str) -> str:
    """Normalize Unicode and punctuation without dropping semantic tokens."""
    if not isinstance(value, str) or not value.strip():
        return ""
    value = unicodedata.normalize("NFKD", value.strip().casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())

def canonical_team_id(country_code: str, canonical_key: str) -> str:
    """Stable ID from a curated key; independent of league and display name."""
    country = (country_code or "").strip().upper()
    key = normalize_alias(canonical_key).replace(" ", "-")
    if not re.fullmatch(r"[A-Z]{2}", country):
        raise ValueError("country_code must be an ISO-3166 alpha-2 code")
    if not key:
        raise ValueError("canonical_key must be a non-empty curated key")
    digest = hashlib.sha256(
        f"football-team-v1|{country}|{key}".encode("utf-8")
    ).hexdigest()[:20]
    return f"tm_{digest}"

def _value(row: dict[str, Any], *names: str) -> str:
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""

def validate_registry(teams: Iterable[dict[str, Any]],
                      aliases: Iterable[dict[str, Any]],
                      memberships: Iterable[dict[str, Any]]) -> list[str]:
    teams, aliases, memberships = list(teams), list(aliases), list(memberships)
    errors: list[str] = []
    team_by_id: dict[str, dict[str, Any]] = {}
    canonical_keys: set[tuple[str, str]] = set()
    for i, team in enumerate(teams, start=2):
        team_id = _value(team, "team_id")
        country = _value(team, "country_code").upper()
        canonical_key = _value(team, "canonical_key")
        status = _value(team, "status").upper()
        if not team_id or not country or not canonical_key:
            errors.append(f"teams.csv:{i}: missing team_id/country_code/canonical_key")
            continue
        try:
            expected = canonical_team_id(country, canonical_key)
        except ValueError as exc:
            errors.append(f"teams.csv:{i}: {exc}")
            continue
        if team_id != expected:
            errors.append(f"teams.csv:{i}: team_id does not match curated canonical key")
        if team_id in team_by_id:
            errors.append(f"teams.csv:{i}: duplicate team_id {team_id}")
        team_by_id[team_id] = team
        ck = (country, normalize_alias(canonical_key))
        if ck in canonical_keys:
            errors.append(f"teams.csv:{i}: duplicate country/canonical_key {ck}")
        canonical_keys.add(ck)
        if status not in VALID_STATUSES:
            errors.append(f"teams.csv:{i}: invalid status {status or '<empty>'}")

    alias_keys: dict[tuple[str, str, str, str], str] = {}
    for i, alias in enumerate(aliases, start=2):
        provider = _value(alias, "provider").casefold()
        league = _value(alias, "league_code").casefold()
        provider_team_id = _value(alias, "provider_team_id")
        normalized = normalize_alias(_value(alias, "alias"))
        team_id = _value(alias, "team_id")
        status = _value(alias, "status").upper()
        if not provider or not team_id or (not provider_team_id and not normalized):
            errors.append(f"team_aliases.csv:{i}: provider, team_id and provider ID or alias required")
            continue
        if team_id not in team_by_id:
            errors.append(f"team_aliases.csv:{i}: unknown team_id {team_id}")
        if status not in VALID_STATUSES:
            errors.append(f"team_aliases.csv:{i}: invalid status {status or '<empty>'}")
        identity = (("id", provider, league, provider_team_id) if provider_team_id
                    else ("name", provider, league, normalized))
        previous = alias_keys.get(identity)
        if previous is not None and previous != team_id:
            errors.append(f"team_aliases.csv:{i}: ambiguous alias/provider identity {identity}")
        else:
            alias_keys[identity] = team_id

    membership_keys: set[tuple[str, str, str]] = set()
    for i, membership in enumerate(memberships, start=2):
        team_id = _value(membership, "team_id")
        competition = _value(membership, "competition_id")
        season = _value(membership, "season")
        status = _value(membership, "status").upper()
        if not team_id or not competition or not season:
            errors.append(f"team_season_memberships.csv:{i}: team_id/competition_id/season required")
            continue
        if team_id not in team_by_id:
            errors.append(f"team_season_memberships.csv:{i}: unknown team_id {team_id}")
        identity = (team_id, competition, season)
        if identity in membership_keys:
            errors.append(f"team_season_memberships.csv:{i}: duplicate season membership {identity}")
        membership_keys.add(identity)
        if status not in VALID_STATUSES:
            errors.append(f"team_season_memberships.csv:{i}: invalid status {status or '<empty>'}")
    return errors

def resolve_team(*, provider: str, league_code: str, season: str,
                 competition_id: str, provider_team_id: str = "", alias: str = "",
                 teams: Iterable[dict[str, Any]], aliases: Iterable[dict[str, Any]],
                 memberships: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Resolve only through an exact provider ID or explicit alias.

    League-scoped mappings take precedence over provider-global mappings.
    An unverified scoped mapping fails closed and never falls through.
    """
    provider_norm = (provider or "").strip().casefold()
    league_norm = (league_code or "").strip().casefold()
    team_rows, alias_rows, membership_rows = list(teams), list(aliases), list(memberships)
    normalized = normalize_alias(alias)

    def matches(scope: str) -> list[dict[str, Any]]:
        found = []
        for row in alias_rows:
            if _value(row, "provider").casefold() != provider_norm:
                continue
            if _value(row, "league_code").casefold() != scope:
                continue
            if provider_team_id and _value(row, "provider_team_id") == str(provider_team_id):
                found.append(row)
            elif not provider_team_id and normalized and normalize_alias(_value(row, "alias")) == normalized:
                found.append(row)
        return found

    scoped = matches(league_norm)
    candidates = scoped if scoped else matches("")
    if len(candidates) != 1:
        return {"status": UNVERIFIED, "team_id": None,
                "reason": "NO_EXACT_ALIAS" if not candidates else "AMBIGUOUS_ALIAS"}
    mapping = candidates[0]
    if _value(mapping, "status").upper() != VERIFIED:
        return {"status": UNVERIFIED, "team_id": None, "reason": "ALIAS_NOT_VERIFIED"}
    team_id = _value(mapping, "team_id")
    team_matches = [t for t in team_rows if _value(t, "team_id") == team_id]
    if len(team_matches) != 1 or _value(team_matches[0], "status").upper() != VERIFIED:
        return {"status": UNVERIFIED, "team_id": None, "reason": "TEAM_NOT_VERIFIED"}
    valid_memberships = [
        m for m in membership_rows
        if _value(m, "team_id") == team_id
        and _value(m, "competition_id") == str(competition_id)
        and _value(m, "season") == str(season)
        and _value(m, "status").upper() == VERIFIED
    ]
    if len(valid_memberships) != 1:
        return {"status": UNVERIFIED, "team_id": None,
                "reason": "SEASON_MEMBERSHIP_NOT_VERIFIED"}
    return {"status": VERIFIED, "team_id": team_id, "reason": "EXACT_EVIDENCE_MATCH"}

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teams", type=Path, required=True)
    parser.add_argument("--aliases", type=Path, required=True)
    parser.add_argument("--memberships", type=Path, required=True)
    args = parser.parse_args()
    teams, aliases, memberships = read_csv(args.teams), read_csv(args.aliases), read_csv(args.memberships)
    errors = validate_registry(teams, aliases, memberships)
    report = {
        "schema": "canonical-team-registry-v1",
        "teams": len(teams), "aliases": len(aliases),
        "season_memberships": len(memberships),
        "status": "FAIL" if errors else "PASS", "errors": errors,
        "populated": bool(teams and aliases and memberships),
        "note": "An empty template passing structural validation is not a populated or verified five-league registry."
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
