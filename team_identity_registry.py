#!/usr/bin/env python3
"""Strict, source-scoped canonical team identity registry.

Team IDs are global and independent of league IDs. League membership is a
separate season-scoped relation. No fuzzy matching or ID generation from a
team display name is performed. Missing/ambiguous evidence fails closed.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path


LEAGUE_FIELDS = {"league_id", "canonical_name", "country_code", "competition_code"}
TEAM_FIELDS = {"team_id", "canonical_name", "country_code", "status", "evidence_url", "observed_at_utc"}
ALIAS_FIELDS = {"league_id", "source_id", "alias", "source_team_id", "team_id", "valid_from", "valid_to", "status", "evidence_url", "observed_at_utc"}
MEMBERSHIP_FIELDS = {"team_id", "league_id", "season", "valid_from", "valid_to", "status", "evidence_url", "observed_at_utc"}


class RegistryError(ValueError):
    """Registry structure or identity integrity failure."""


def normalize_alias(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    if not path.exists():
        raise RegistryError(f"MISSING_REGISTRY_FILE:{path.name}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise RegistryError(f"INVALID_HEADER:{path.name}")
        rows = list(reader)
    for number, row in enumerate(rows, start=2):
        if any(row.get(field) is None for field in required):
            raise RegistryError(f"MISSING_FIELD:{path.name}:{number}")
        nonempty_required = required - {"valid_to", "source_team_id"}
        if any(not str(row.get(field, "")).strip() for field in nonempty_required):
            raise RegistryError(f"EMPTY_REQUIRED_FIELD:{path.name}:{number}")
    return rows


def _unique(rows: list[dict[str, str]], field: str, label: str) -> None:
    values = [row[field].strip() for row in rows]
    if len(values) != len(set(values)):
        raise RegistryError(f"DUPLICATE_{label}:{field}")


def _validate_evidence(rows: list[dict[str, str]], label: str) -> None:
    for number, row in enumerate(rows, start=2):
        if not row["evidence_url"].startswith(("https://", "http://")):
            raise RegistryError(f"INVALID_EVIDENCE_URL:{label}:{number}")
        try:
            observed = datetime.fromisoformat(row["observed_at_utc"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise RegistryError(f"INVALID_OBSERVED_AT:{label}:{number}") from exc
        if observed.tzinfo is None or observed.utcoffset() is None:
            raise RegistryError(f"NAIVE_OBSERVED_AT:{label}:{number}")
        if "valid_from" in row:
            try:
                date.fromisoformat(row["valid_from"])
                if row.get("valid_to"):
                    date.fromisoformat(row["valid_to"])
            except ValueError as exc:
                raise RegistryError(f"INVALID_VALIDITY_DATE:{label}:{number}") from exc


def _active_on(row: dict[str, str], match_date: date) -> bool:
    start = date.fromisoformat(row["valid_from"])
    end = date.fromisoformat(row["valid_to"]) if row["valid_to"] else None
    return start <= match_date and (end is None or match_date <= end)


@dataclass(frozen=True)
class Resolution:
    status: str
    team_id: str | None = None
    canonical_name: str | None = None
    reason: str | None = None


class TeamIdentityRegistry:
    def __init__(self, data_dir: str | Path):
        root = Path(data_dir)
        self.leagues = _read_csv(root / "league_registry.csv", LEAGUE_FIELDS)
        self.teams = _read_csv(root / "team_registry.csv", TEAM_FIELDS)
        self.aliases = _read_csv(root / "team_aliases.csv", ALIAS_FIELDS)
        self.memberships = _read_csv(root / "team_membership.csv", MEMBERSHIP_FIELDS)
        _unique(self.leagues, "league_id", "LEAGUE_ID")
        _unique(self.teams, "team_id", "TEAM_ID")
        _validate_evidence(self.teams, "TEAM")
        _validate_evidence(self.aliases, "ALIAS")
        _validate_evidence(self.memberships, "MEMBERSHIP")
        league_ids = {r["league_id"].strip() for r in self.leagues}
        team_ids = {r["team_id"].strip() for r in self.teams}
        alias_rows_seen = set()
        provider_id_rows_seen = set()
        for row in self.aliases:
            if row["league_id"] not in league_ids or row["team_id"] not in team_ids:
                raise RegistryError("ALIAS_REFERENCES_UNKNOWN_LEAGUE_OR_TEAM")
            alias_key = normalize_alias(row["alias"])
            if not alias_key:
                raise RegistryError("EMPTY_NORMALIZED_ALIAS")
            provider_team_id = row.get("source_team_id", "").strip()
            duplicate_key = (row["league_id"], row["source_id"], alias_key, row["team_id"],
                             row["valid_from"], row["valid_to"], provider_team_id)
            if duplicate_key in alias_rows_seen:
                raise RegistryError("DUPLICATE_ALIAS_RECORD")
            alias_rows_seen.add(duplicate_key)
            if provider_team_id:
                provider_id_key = (row["league_id"], row["source_id"], provider_team_id,
                                   row["valid_from"], row["valid_to"])
                if provider_id_key in provider_id_rows_seen:
                    raise RegistryError("DUPLICATE_PROVIDER_TEAM_ID")
                provider_id_rows_seen.add(provider_id_key)
        membership_keys = set()
        for row in self.memberships:
            if row["league_id"] not in league_ids or row["team_id"] not in team_ids:
                raise RegistryError("MEMBERSHIP_REFERENCES_UNKNOWN_LEAGUE_OR_TEAM")
            membership_key = (row["team_id"].strip(), row["league_id"].strip(), row["season"].strip())
            if membership_key in membership_keys:
                raise RegistryError("DUPLICATE_MEMBERSHIP_RECORD")
            membership_keys.add(membership_key)
        self._team_by_id = {r["team_id"].strip(): r for r in self.teams}
        self._alias_index: dict[tuple[str, str, str], list[dict[str, str]]] = {}
        for row in self.aliases:
            key = (row["league_id"].strip(), row["source_id"].strip(), normalize_alias(row["alias"]))
            self._alias_index.setdefault(key, []).append(row)

    def resolve(self, league_id: str, source_id: str, source_name: str,
                season: str | None = None, match_date: str | None = None) -> Resolution:
        key = (league_id, source_id, normalize_alias(source_name))
        rows = self._alias_index.get(key, [])
        if not rows:
            return Resolution("UNVERIFIED", reason="ALIAS_NOT_REGISTERED")
        parsed_date = None
        if match_date is not None:
            try:
                parsed_date = date.fromisoformat(match_date)
            except ValueError:
                return Resolution("UNVERIFIED", reason="INVALID_MATCH_DATE")
            rows = [r for r in rows if _active_on(r, parsed_date)]
            if not rows:
                return Resolution("UNVERIFIED", reason="ALIAS_OUTSIDE_VALIDITY")
        verified_rows = [r for r in rows if r["status"].upper() == "VERIFIED"]
        if not verified_rows:
            return Resolution("UNVERIFIED", reason="ALIAS_NOT_VERIFIED")
        matches = {r["team_id"].strip() for r in verified_rows}
        if len(matches) != 1:
            return Resolution("UNVERIFIED", reason="AMBIGUOUS_ALIAS")
        team_id = next(iter(matches))
        team = self._team_by_id[team_id]
        if team.get("status", "").upper() != "VERIFIED":
            return Resolution("UNVERIFIED", reason="TEAM_RECORD_NOT_VERIFIED")
        if season is not None:
            eligible = [m for m in self.memberships if m["team_id"] == team_id
                        and m["league_id"] == league_id and m["season"] == season
                        and m["status"].upper() == "VERIFIED"
                        and (parsed_date is None or _active_on(m, parsed_date))]
            if len(eligible) != 1:
                return Resolution("UNVERIFIED", reason="SEASON_MEMBERSHIP_NOT_UNIQUELY_VERIFIED")
        return Resolution("VERIFIED", team_id=team_id, canonical_name=team["canonical_name"])

    def resolve_provider_id(self, league_id: str, source_id: str, source_team_id: str,
                            season: str | None = None, match_date: str | None = None) -> Resolution:
        provider_id = str(source_team_id or "").strip()
        if not provider_id:
            return Resolution("UNVERIFIED", reason="PROVIDER_TEAM_ID_MISSING")
        rows = [row for row in self.aliases
                if row["league_id"].strip() == league_id
                and row["source_id"].strip() == source_id
                and row.get("source_team_id", "").strip() == provider_id]
        if not rows:
            return Resolution("UNVERIFIED", reason="PROVIDER_TEAM_ID_NOT_REGISTERED")
        if match_date is not None:
            try:
                parsed_date = date.fromisoformat(match_date)
            except ValueError:
                return Resolution("UNVERIFIED", reason="INVALID_MATCH_DATE")
            rows = [row for row in rows if _active_on(row, parsed_date)]
            if not rows:
                return Resolution("UNVERIFIED", reason="PROVIDER_TEAM_ID_OUTSIDE_VALIDITY")
        verified = [row for row in rows if row["status"].upper() == "VERIFIED"]
        team_ids = {row["team_id"].strip() for row in verified}
        if len(team_ids) != 1:
            return Resolution("UNVERIFIED", reason="PROVIDER_TEAM_ID_NOT_UNIQUELY_VERIFIED")
        chosen = sorted(verified, key=lambda row: row["alias"])[0]
        return self.resolve(league_id, source_id, chosen["alias"], season, match_date)

    def resolve_fixture(self, league_id: str, source_id: str, home_name: str, away_name: str,
                        season: str | None = None, match_date: str | None = None) -> tuple[Resolution, Resolution, str]:
        home = self.resolve(league_id, source_id, home_name, season, match_date)
        away = self.resolve(league_id, source_id, away_name, season, match_date)
        if home.status != "VERIFIED" or away.status != "VERIFIED":
            return home, away, "UNVERIFIED"
        if home.team_id == away.team_id:
            return home, away, "UNVERIFIED"
        return home, away, "VERIFIED"
