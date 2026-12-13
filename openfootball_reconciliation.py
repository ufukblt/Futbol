#!/usr/bin/env python3
"""Conservative OpenFootball ↔ Open-Matchday result reconciliation.

OpenFootball is an independent cross-check only. A source marked STALE,
UNKNOWN or FUTURE is never eligible to verify current fixtures/results.
Only exact date, league, direction-preserving team identity and score matches
are accepted. Ambiguities and score conflicts remain explicit.
"""
from __future__ import annotations
import argparse, csv, json, unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_ALIASES = ROOT / "team_alias_registry_v64.json"
LEAGUES = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return "".join(c.lower() for c in value if c.isalnum())


def load_registry(path=DEFAULT_ALIASES):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != "team-alias-registry-v1":
        raise ValueError("unsupported team alias registry schema")
    return data


def validate_alias_registry(registry):
    if registry.get("schema") != "team-alias-registry-v1":
        raise ValueError("unsupported team alias registry schema")
    for league, sources in registry.get("aliases", {}).items():
        if not isinstance(sources, dict):
            raise ValueError(f"alias sources must be a mapping: {league}")
        for source, mapping in sources.items():
            if not isinstance(mapping, dict):
                raise ValueError(f"alias mapping must be a mapping: {league}/{source}")
            seen = {}
            for alias, target in mapping.items():
                alias_key, target_key = norm(alias), norm(target)
                if not alias_key or not target_key:
                    raise ValueError(f"blank alias or canonical key: {league}/{source}")
                if alias_key in seen and seen[alias_key] != target_key:
                    raise ValueError(
                        f"normalized alias collision maps to multiple teams: {league}/{source}/{alias}"
                    )
                # Duplicate normalized spellings are harmless only when they resolve
                # to the same canonical team (e.g. "Man Utd" and "man utd").
                seen[alias_key] = target_key
    return True


def canonical_team(league, source, name, registry):
    validate_alias_registry(registry)
    raw = norm(name)
    mapping = registry.get("aliases", {}).get(league, {}).get(source, {})
    normalized = {norm(alias): norm(key) for alias, key in mapping.items()}
    return normalized.get(raw, raw)


def source_freshness(manifest, league):
    rows = [r for r in manifest.get("records", []) if r.get("league") == league]
    if not rows:
        return "UNKNOWN"
    statuses = {r.get("freshness_status", "UNKNOWN") for r in rows}
    if "FUTURE" in statuses:
        return "FUTURE"
    if "UNKNOWN" in statuses:
        return "UNKNOWN"
    if "STALE" in statuses:
        return "STALE"
    if all(r.get("model_use_eligible") is True for r in rows):
        return "FRESH"
    return "INELIGIBLE"


def open_matchday_snapshot_status(manifest, now=None, max_age_hours=72):
    """Require a timezone-aware, recent Open-Matchday retrieval timestamp."""
    now = now or datetime.now(timezone.utc)
    stamp = manifest.get("created_at_utc")
    if not stamp:
        return "UNKNOWN"
    try:
        captured = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if captured.tzinfo is None:
            return "UNKNOWN"
        age = (now - captured.astimezone(timezone.utc)).total_seconds() / 3600
    except (TypeError, ValueError):
        return "UNKNOWN"
    if age < -5/60:
        return "FUTURE"
    if age > max_age_hours:
        return "STALE"
    return "FRESH"


def validate_rows(rows, source):
    out = []
    for row in rows:
        league = row.get("league")
        day = str(row.get("date") or "")[:10]
        home, away = row.get("home"), row.get("away")
        if league not in LEAGUES or not day or not home or not away:
            continue
        try:
            datetime.fromisoformat(day)
        except ValueError:
            continue
        hg, ag = row.get("home_goals"), row.get("away_goals")
        if hg in ("", None) or ag in ("", None):
            hg = ag = None
        else:
            try:
                hg, ag = int(hg), int(ag)
                if hg < 0 or ag < 0:
                    raise ValueError
            except (TypeError, ValueError):
                hg = ag = None
        out.append({"source": source, "league": league, "date": day,
                    "home": str(home), "away": str(away),
                    "home_goals": hg, "away_goals": ag})
    return out


def read_open_matchday(manifest, root):
    rows = []
    for meta in manifest.get("records", []):
        if meta.get("dataset") != "results" or meta.get("status") != "FETCHED":
            continue
        path = Path(root) / "data_snapshots" / meta["snapshot_dir"] / meta["file"]
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                rows.append({"league": meta.get("league"), "date": row.get("date"),
                             "home": row.get("home"), "away": row.get("away"),
                             "home_goals": row.get("ft_home"),
                             "away_goals": row.get("ft_away")})
    return validate_rows(rows, "Open-Matchday")


def reconcile_records(openfootball_manifest, open_matchday_rows, registry, open_matchday_status="FRESH"):
    of_rows = validate_rows(openfootball_manifest.get("matches", []), "OpenFootball")
    om_rows = validate_rows(open_matchday_rows, "Open-Matchday")
    by_key = defaultdict(list)
    for row in om_rows:
        key = (row["league"], row["date"],
               canonical_team(row["league"], "Open-Matchday", row["home"], registry),
               canonical_team(row["league"], "Open-Matchday", row["away"], registry))
        by_key[key].append(row)

    league_status = {league: source_freshness(openfootball_manifest, league) for league in LEAGUES}
    results = []
    for row in of_rows:
        league = row["league"]
        status = league_status[league]
        base = {"league": league, "date": row["date"], "openfootball_home": row["home"],
                "openfootball_away": row["away"], "openfootball_score": None}
        if row["home_goals"] is not None:
            base["openfootball_score"] = [row["home_goals"], row["away_goals"]]
        if status != "FRESH":
            results.append({**base, "status": "SOURCE_OPENFOOTBALL_" + status,
                            "reason": "OpenFootball upstream content is not freshness-eligible"})
            continue
        if open_matchday_status != "FRESH":
            results.append({**base, "status": "SOURCE_OPEN_MATCHDAY_" + open_matchday_status,
                            "reason": "Open-Matchday retrieval snapshot is not freshness-eligible"})
            continue
        key = (league, row["date"],
               canonical_team(league, "OpenFootball", row["home"], registry),
               canonical_team(league, "OpenFootball", row["away"], registry))
        candidates = by_key.get(key, [])
        if len(candidates) > 1:
            results.append({**base, "status": "AMBIGUOUS",
                            "candidate_count": len(candidates)})
        elif not candidates:
            results.append({**base, "status": "UNMATCHED"})
        else:
            other = candidates[0]
            other_score = ([other["home_goals"], other["away_goals"]]
                           if other["home_goals"] is not None else None)
            if base["openfootball_score"] is None or other_score is None:
                match_status = "MATCHED_FIXTURE_SCORE_UNKNOWN"
            elif base["openfootball_score"] == other_score:
                match_status = "MATCHED_SCORE"
            else:
                match_status = "SCORE_CONFLICT"
            results.append({**base, "status": match_status,
                            "open_matchday_home": other["home"],
                            "open_matchday_away": other["away"],
                            "open_matchday_score": other_score})
    counts = defaultdict(int)
    for row in results:
        counts[row["status"]] += 1
    return {"schema": "openfootball-cross-source-reconciliation-v1",
            "source_freshness_by_league": league_status,
            "open_matchday_snapshot_status": open_matchday_status,
            "method": "Exact league/date/home-away identity via explicit source-specific aliases; no fuzzy joins; scores compared only after fixture identity match.",
            "counts": dict(sorted(counts.items())), "total": len(results),
            "records": results,
            "policy": "OpenFootball never overwrites canonical data. Stale/unknown sources cannot verify matches. Conflicts and ambiguities remain unresolved."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--openfootball", default="openfootball_snapshots/latest.json")
    parser.add_argument("--open-matchday", default="data_snapshots/latest.json")
    parser.add_argument("--root", default=".")
    parser.add_argument("--aliases", default=str(DEFAULT_ALIASES))
    parser.add_argument("--out", default="reconciliation_reports/fixture_reconciliation_latest.json")
    parser.add_argument("--score-out", default="reconciliation_reports/score_conflicts_latest.json")
    args = parser.parse_args()
    of = json.loads(Path(args.openfootball).read_text(encoding="utf-8"))
    om = json.loads(Path(args.open_matchday).read_text(encoding="utf-8"))
    om_status = open_matchday_snapshot_status(om)
    report = reconcile_records(of, read_open_matchday(om, args.root), load_registry(args.aliases),
                               open_matchday_status=om_status)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    score_target = Path(args.score_out)
    score_target.parent.mkdir(parents=True, exist_ok=True)
    score_report = {"schema": "score-conflict-report-v1",
                    "source_freshness_by_league": report["source_freshness_by_league"],
                    "open_matchday_snapshot_status": report["open_matchday_snapshot_status"],
                    "count": report["counts"].get("SCORE_CONFLICT", 0),
                    "conflicts": [r for r in report["records"] if r.get("status") == "SCORE_CONFLICT"],
                    "policy": "Conflicting scores are reported separately; no source overwrites another."}
    score_target.write_text(json.dumps(score_report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"total": report["total"], "counts": report["counts"],
                      "freshness": report["source_freshness_by_league"]}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
