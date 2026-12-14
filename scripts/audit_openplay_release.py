#!/usr/bin/env python3
"""Download selected OpenPlay release tables, verify SHA-256, emit aggregate-only QA."""
import hashlib, json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd

REPO = "nlbair/openplay"
TAG = "data-v0.1.0"
ASSETS = ["checksums.json", "matches.parquet", "shots.parquet", "team_match_stats.parquet",
          "coverage.csv", "known_gaps.csv", "data_issues.csv"]
TARGET = {"eng": "Premier League", "esp": "La Liga", "ita": "Serie A",
          "ger": "Bundesliga", "fra": "Ligue 1"}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def download_asset(session: requests.Session, release: dict, name: str, dest: Path):
    asset = next((a for a in release.get("assets", []) if a["name"] == name), None)
    if not asset:
        raise RuntimeError(f"Release asset missing: {name}")
    with session.get(asset["browser_download_url"], stream=True, timeout=(30, 900)) as r:
        r.raise_for_status()
        with dest.open("wb") as out:
            for chunk in r.iter_content(1024 * 1024):
                if chunk:
                    out.write(chunk)

def main():
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    s = requests.Session()
    s.headers.update(headers)
    url = f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}"
    rel = s.get(url, timeout=30)
    rel.raise_for_status()
    release = rel.json()

    with tempfile.TemporaryDirectory(prefix="openplay-audit-") as td:
        root = Path(td)
        for name in ASSETS:
            download_asset(s, release, name, root / name)
        checksums = json.loads((root / "checksums.json").read_text())
        verified = {}
        for name in ASSETS[1:]:
            expected = checksums.get(name, {}).get("sha256")
            if not expected:
                raise RuntimeError(f"No SHA-256 entry for {name}")
            actual = sha256(root / name)
            if actual.lower() != expected.lower():
                raise RuntimeError(f"SHA-256 mismatch for {name}: expected {expected}, got {actual}")
            verified[name] = {"sha256": actual, "bytes": (root / name).stat().st_size}

        matches = pd.read_parquet(root / "matches.parquet")
        shots = pd.read_parquet(root / "shots.parquet")
        teams = pd.read_parquet(root / "team_match_stats.parquet")
        coverage = pd.read_csv(root / "coverage.csv")
        gaps = pd.read_csv(root / "known_gaps.csv")
        issues = pd.read_csv(root / "data_issues.csv")

        m = matches[matches["comp"].isin(TARGET)].copy()
        sh = shots[shots["comp"].isin(TARGET)].copy()
        tm = teams[teams["comp"].isin(TARGET)].copy()
        league_rows = {}
        for code, league in TARGET.items():
            lm = m[m.comp == code]
            ls = sh[sh.comp == code]
            lt = tm[tm.comp == code]
            lc = coverage[coverage.comp == code]
            lg = gaps[gaps.comp == code]
            li = issues[issues.comp == code]
            league_rows[league] = {
                "match_rows": int(len(lm)),
                "unique_match_ids": int(lm.match_id.nunique()),
                "duplicate_match_ids": int(lm.duplicated(["comp", "season", "match_id"]).sum()),
                "seasons": sorted(str(x) for x in lm.season.dropna().unique()),
                "shot_rows": int(len(ls)),
                "shots_with_xg": int(ls.xg.notna().sum()) if "xg" in ls else 0,
                "shots_missing_xg": int(ls.xg.isna().sum()) if "xg" in ls else int(len(ls)),
                "penalty_shots": int(ls.penalty.fillna(False).astype(bool).sum()) if "penalty" in ls else None,
                "shootout_shots": int(ls.is_shootout.fillna(False).astype(bool).sum()) if "is_shootout" in ls else None,
                "team_match_rows": int(len(lt)),
                "team_xg_nonnull": int(lt.xg.notna().sum()) if "xg" in lt else None,
                "team_xga_nonnull": int(lt.xg_against.notna().sum()) if "xg_against" in lt else None,
                "coverage_rows": int(len(lc)),
                "known_gap_rows": int(len(lg)),
                "known_issue_rows": int(len(li)),
            }
        summary = {
            "audit_utc": datetime.now(timezone.utc).isoformat(),
            "release": TAG,
            "release_published_at": release.get("published_at"),
            "attribution": "OpenPlay (Noah Bair), CC BY 4.0",
            "scope_note": "Aggregate QA only; no raw source rows committed. Upstream WhoScored provenance/right chain remains separately unresolved.",
            "verified_assets": verified,
            "five_league_totals": {
                "match_rows": int(len(m)),
                "shot_rows": int(len(sh)),
                "team_match_rows": int(len(tm)),
                "known_gap_rows": int(len(gaps[gaps.comp.isin(TARGET)])),
                "known_issue_rows": int(len(issues[issues.comp.isin(TARGET)])),
            },
            "leagues": league_rows,
            "validation": {
                "match_ids_unique_within_comp_season": bool(not m.duplicated(["comp", "season", "match_id"]).any()),
                "shots_table_has_xg": bool("xg" in sh.columns),
                "team_table_has_xga": bool("xg_against" in tm.columns),
                "raw_data_committed": False,
            },
        }
        out = Path("reports")
        out.mkdir(exist_ok=True)
        (out / "openplay_release_audit.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
        md = ["# OpenPlay release aggregate QA", "", f"Audit UTC: {summary['audit_utc']}",
              f"Release: {TAG}", "Attribution: OpenPlay (Noah Bair), CC BY 4.0",
              "", "Raw Parquet/CSV rows are not committed; only SHA-256 and aggregate counts are retained.",
              "Upstream WhoScored provenance/right chain remains unresolved.", "",
              "| League | Matches | Shots | Shots with xG | Team rows | Team xGA rows | Gaps | Issues |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for league, row in league_rows.items():
            md.append(f"| {league} | {row['match_rows']} | {row['shot_rows']} | {row['shots_with_xg']} | {row['team_match_rows']} | {row['team_xga_nonnull']} | {row['known_gap_rows']} | {row['known_issue_rows']} |")
        md += ["", "## Verified assets", ""]
        for name, item in verified.items():
            md.append(f"- {name} — {item['bytes']} bytes — SHA-256 {item['sha256']}")
        md += ["", "## Validation", "", f"- Unique match IDs within competition-season: {summary['validation']['match_ids_unique_within_comp_season']}",
               f"- Shot table has xG: {summary['validation']['shots_table_has_xg']}",
               f"- Team table has xGA: {summary['validation']['team_table_has_xga']}",
               "- Raw data committed: no"]
        (out / "openplay_release_audit.md").write_text("\n".join(md) + "\n")

if __name__ == "__main__":
    main()
