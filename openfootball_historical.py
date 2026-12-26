#!/usr/bin/env python3
"""Fetch a pinned, CC0 OpenFootball 2025/26 results cohort into an isolated CSV.

This is a score/results-only research source. It is never merged with xG or the
canonical workbook. Repository commits are pinned for repeatable retrieval.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, re, time, urllib.error, urllib.request
from datetime import date
from pathlib import Path

SEASON = "2025-26"
SOURCES = {
    "Premier League": ("openfootball/england", "6e4993ec11ef5f5951ad0d6406f2c98eafa57c34", "2025-26/1-premierleague.txt"),
    "La Liga": ("openfootball/espana", "2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd", "2025-26/1-liga.txt"),
    "Bundesliga": ("openfootball/deutschland", "c34532ab6950aa0089ef1c736ffdb8c818c3356f", "2025-26/1-bundesliga.txt"),
    "Serie A": ("openfootball/italy", "a2397b0ffd9cbbb609c77950f9e496de28f4db99", "2025-26/1-seriea.txt"),
    "Ligue 1": ("openfootball/europe", "63df627f3c87ce71708f016522ea236cf74332c3", "france/2025-26_fr1.txt"),
}
DATE_RE = re.compile(r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?$")
TIME_PREFIX = r"(?:\d{1,2}:\d{2}\s+)?"
MATCH_RE = re.compile(r"^\s*" + TIME_PREFIX + r"(.+?)\s+(\d{1,2})-(\d{1,2})(?:\s+\([^)]*\))?\s+(.+?)\s*$")
MATCH_RE_V = re.compile(r"^\s*" + TIME_PREFIX + r"(.+?)\s+v\s+(.+?)\s+(\d{1,2})-(\d{1,2})(?:\s+\([^)]*\))?\s*$")
MONTHS = {m:i for i,m in enumerate(("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"),1)}

def parse_source_text(text: str, league: str, season_start: int = 2025, season_label: str | None = None):
    rows=[]; current_date=None; current_year=season_start; last_month=None
    label = season_label or SEASON
    for line_no,line in enumerate(text.splitlines(),1):
        raw=line.rstrip()
        dm=DATE_RE.match(raw.strip())
        if dm:
            month=MONTHS[dm.group(1)]; day=int(dm.group(2))
            if dm.group(3):
                current_year=int(dm.group(3))
            elif last_month is not None and last_month >= 7 and month <= 6 and current_year <= season_start:
                # Only Aug–Dec -> Jan–Jun is a season-year rollover. A postponed
                # fixture listed out of order (e.g. Apr then Feb) stays in-year.
                current_year=season_start+1
            try:
                current_date=date(current_year,month,day)
            except ValueError as exc:
                raise ValueError(
                    f"{league}: invalid date at line {line_no}: {raw.strip()} "
                    f"(resolved year={current_year})"
                ) from exc
            last_month=month
            continue
        legacy=MATCH_RE_V.match(raw)
        if legacy:
            home,away,hg,ag=legacy.groups()
        else:
            mm=MATCH_RE.match(raw)
            if not mm:
                continue
            home,hg,ag,away=mm.groups()
        if current_date is None:
            raise ValueError(f"{league}: match before date at line {line_no}")
        home=home.strip(); away=away.strip()
        if not home or not away or home.casefold()==away.casefold():
            raise ValueError(f"{league}: invalid teams at line {line_no}")
        rows.append({"date":current_date.isoformat(),"league":league,
                     "home":home,"away":away,"home_goals":int(hg),"away_goals":int(ag),
                     "source":"OpenFootball","season":label})
    keys=[(r["date"],r["league"],r["home"],r["away"]) for r in rows]
    if len(keys)!=len(set(keys)):
        raise ValueError(f"{league}: duplicate fixture keys")
    if not rows:
        raise ValueError(f"{league}: no completed matches parsed")
    return rows

def fetch_bytes(url: str, retries: int = 4, sleeper=None) -> bytes:
    """Fetch pinned source bytes with bounded retry for transient upstream failures."""
    sleeper = sleeper or time.sleep
    request=urllib.request.Request(url,headers={"User-Agent":"Futbol-Phase1-Research/1.0"})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request,timeout=30) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}: {url}")
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (408,429,500,502,503,504) or attempt >= retries:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt >= retries:
                raise
        sleeper(min(2 ** attempt, 16))
    raise RuntimeError(f"Retry budget exhausted: {url}")

def collect(out_dir: Path, fetcher=fetch_bytes):
    all_rows=[]; manifest={"schema":"openfootball-results-cohort-v1","season":SEASON,
        "license":"CC0-1.0","data_scope":"completed domestic league scores only; no xG, lineups, injuries or odds",
        "sources":{}}
    for league,(repo,commit,path) in SOURCES.items():
        url=f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
        raw=fetcher(url); digest=hashlib.sha256(raw).hexdigest()
        rows=parse_source_text(raw.decode("utf-8-sig"),league)
        all_rows.extend(rows)
        manifest["sources"][league]={"repository":repo,"commit":commit,"path":path,
            "url":url,"sha256":digest,"bytes":len(raw),"matches":len(rows),
            "date_min":min(r["date"] for r in rows),"date_max":max(r["date"] for r in rows)}
    keys=[(r["date"],r["league"],r["home"],r["away"]) for r in all_rows]
    if len(keys)!=len(set(keys)):
        raise ValueError("duplicate canonical keys across collected cohort")
    out_dir.mkdir(parents=True,exist_ok=True)
    csv_path=out_dir/"openfootball_2025_26_results.csv"
    fields=["date","league","home","away","home_goals","away_goals","source","season"]
    with csv_path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(sorted(all_rows,key=lambda r:(r["date"],r["league"],r["home"],r["away"])))
    manifest["total_matches"]=len(all_rows)
    manifest["csv_sha256"]=hashlib.sha256(csv_path.read_bytes()).hexdigest()
    (out_dir/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return manifest

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default="research_outputs/openfootball_2025_26")
    args=ap.parse_args()
    print(json.dumps(collect(Path(args.out)),ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
