#!/usr/bin/env python3
"""Download and independently reconcile XGMind results against CC-BY result archives.

No xG values are compared here. No provider rows are promoted or merged.
"""
from __future__ import annotations
import csv, hashlib, io, json, re, sys, urllib.request, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unicodedata import normalize

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reconciliation_output"
RAW = OUT / "raw"
RAW.mkdir(parents=True, exist_ok=True)
URLS = {
    "football_charts": "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/resolve/main/football_charts_matches.csv",
    "wfd": "https://huggingface.co/datasets/mattcrawford/world-football-match-results/resolve/main/wfd-match-results-v1.0.0.zip",
    "xgmind": "https://raw.githubusercontent.com/ddzyx/xgmind-football-xg-dataset/main/data/european_football_xg_matches.csv",
}
WFD_EXPECTED_SHA256 = "cdaa881c3e5816bc729d7e0f2050644899f4092f007099f55aa418ec11eaddb8"
ADMINISTRATIVE_AWARD_OVERRIDES = {
    ("Bundesliga", "2024-12-14", "unionberlin", "vflbochum"): {
        "played_score": (1, 1), "awarded_score": (0, 2),
        "evidence": "https://www.bundesliga.com/en/bundesliga/matchday/2024-2025/14/1-fc-union-berlin-vs-vfl-bochum-1848/chunk-GM5XRSZV.js",
        "note": "Match ended 1-1 on the pitch; DFB later awarded 0-2 to Bochum. Preserve both result semantics."
    }
}
TARGETS = {
    ("England", "Premier League"): "Premier League",
    ("Spain", "La Liga"): "La Liga",
    ("Germany", "Bundesliga"): "Bundesliga",
    ("Italy", "Serie A"): "Serie A",
    ("France", "Ligue 1"): "Ligue 1",
}
TARGET_COUNTRY = {"Premier League":"England","La Liga":"Spain","Bundesliga":"Germany","Serie A":"Italy","Ligue 1":"France"}
ALIASES = {
    "man utd": "manchester united", "man city": "manchester city",
    "nottm forest": "nottingham forest", "spurs": "tottenham hotspur",
    "atletico de madrid": "atletico madrid", "athletic bilbao": "athletic club",
    "fc barcelona": "barcelona", "real betis": "real betis",
    "bayern munchen": "bayern munich", "fc bayern munchen": "bayern munich",
    "bayer 04 leverkusen": "bayer leverkusen", "1 fc koln": "cologne", "fc koln": "cologne", "fc cologne": "cologne",
    "milan": "ac milan", "roma": "as roma",
    "losc lille": "lille", "olympique lyonnais": "lyon",
    "olympique de marseille": "marseille", "ogc nice": "nice",
    "rc lens": "lens", "stade rennais fc": "stade rennais",
    "stade brestois 29": "brest", "rc strasbourg alsace": "strasbourg",
    "manchester utd": "manchester united", "nottingham": "nottingham forest",
    "sheffield utd": "sheffield united", "newcastle": "newcastle united",
    "ipswich": "ipswich town", "leeds": "leeds united", "tottenham": "tottenham hotspur",
    "brighton": "brighton hove albion", "west ham": "west ham united",
    "ath bilbao": "athletic club", "atl madrid": "atletico madrid",
    "atl. madrid": "atletico madrid", "betis": "real betis",
    "clermont foot": "clermont", "psg": "paris saint germain",
    "st etienne": "saint etienne", "verona": "hellas verona",
    "b monchengladbach": "borussia monchengladbach", "bayern munich": "bayern munich",
    "augsburg": "fc augsburg", "bochum": "vfl bochum", "darmstadt": "sv darmstadt 98",
    "dortmund": "borussia dortmund", "freiburg": "sc freiburg",
    "heidenheim": "1 fc heidenheim", "hoffenheim": "1899 hoffenheim",
    "mainz": "fsv mainz 05", "stuttgart": "vfb stuttgart",
    "st pauli": "fc st pauli", "wolfsburg": "vfl wolfsburg",
}
def sha256(b: bytes) -> str: return hashlib.sha256(b).hexdigest()
def fetch(name: str, url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent":"Futbol-Phase1-Reconciliation/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    (RAW / name).write_bytes(data)
    return data
def norm(s) -> str:
    s = normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)
def team(s) -> str:
    raw = normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    raw = re.sub(r"[^a-z0-9 ]+", " ", raw)
    raw = " ".join(raw.split())
    raw = ALIASES.get(raw, raw)
    tokens = raw.split()
    if tokens and tokens[0] == "afc":
        tokens = tokens[1:]
    while tokens and tokens[-1] in {"fc", "afc", "cf", "sc"}:
        tokens = tokens[:-1]
    return norm(" ".join(tokens))
def parse_day(s):
    if not s: return None
    try: return date.fromisoformat(str(s)[:10])
    except ValueError: return None
def score_pair(h, a):
    try: return int(h), int(a)
    except (TypeError, ValueError): return None

def read_csv_bytes(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))

def main():
    started = datetime.now(timezone.utc).isoformat()
    fc_raw = fetch("football_charts_matches.csv", URLS["football_charts"])
    wfd_raw = fetch("wfd-match-results-v1.0.0.zip", URLS["wfd"])
    xg_raw = fetch("european_football_xg_matches.csv", URLS["xgmind"])
    hashes = {k: sha256(v) for k,v in [("football_charts",fc_raw),("wfd",wfd_raw),("xgmind",xg_raw)]}
    if hashes["wfd"] != WFD_EXPECTED_SHA256:
        raise RuntimeError(f"WFD_SHA256_MISMATCH expected={WFD_EXPECTED_SHA256} actual={hashes['wfd']}")
    fc = read_csv_bytes(fc_raw)
    xgm = read_csv_bytes(xg_raw)
    if not fc or not {"country","league_name","match_date","home_team","away_team","home_goals","away_goals"} <= set(fc[0]):
        raise RuntimeError("FOOTBALL_CHARTS_SCHEMA_MISMATCH")
    if not xgm or not {"country","league","match_date","home_team","away_team","home_score","away_score"} <= set(xgm[0]):
        raise RuntimeError("XGMIND_SCHEMA_MISMATCH")
    # WFD archive contains a single matches CSV plus supporting metadata.
    with zipfile.ZipFile(io.BytesIO(wfd_raw)) as z:
        names = z.namelist()
        match_file = next((n for n in names if n.endswith("matches.csv")), None)
        if not match_file: raise RuntimeError(f"WFD_MATCHES_CSV_NOT_FOUND:{names}")
        wfd_rows = read_csv_bytes(z.read(match_file))
    # Filter target competitions strictly by country + competition name.
    refs = defaultdict(list)
    for r in fc:
        league = TARGETS.get((r.get("country"), r.get("league_name")))
        if not league: continue
        d = parse_day(r.get("match_date"))
        if not d: continue
        refs[league].append({
            "date": d, "home": team(r.get("home_team")), "away": team(r.get("away_team")),
            "score": score_pair(r.get("home_goals"), r.get("away_goals")),
            "season": r.get("season"), "source_id": r.get("league"),
        })
    xgm_by_league = defaultdict(list)
    for r in xgm:
        league = r.get("league")
        if league not in set(TARGETS.values()) or r.get("country") != TARGET_COUNTRY.get(league): continue
        d = parse_day(r.get("match_date"))
        if not d: continue
        xgm_by_league[league].append({
            "date": d, "home": team(r.get("home_team")), "away": team(r.get("away_team")),
            "score": score_pair(r.get("home_score"), r.get("away_score")),
            "season_year": r.get("season_year"), "match_id": r.get("match_id"),
        })
    league_reports = {}
    for league in TARGETS.values():
        ref = refs[league]
        xs = xgm_by_league[league]
        index = defaultdict(list)
        for q in ref: index[(q["home"],q["away"])].append(q)
        matched, score_disagree, ambiguous, unmatched = [], [], 0, []
        used_ref = set()
        for x in xs:
            candidates = [q for q in index[(x["home"],x["away"])] if abs((q["date"]-x["date"]).days) <= 1]
            if len(candidates) != 1:
                if len(candidates) > 1: ambiguous += 1
                else: unmatched.append(x)
                continue
            q = candidates[0]
            used_ref.add(id(q))
            item = {"xgmind_match_id":x["match_id"],"xgmind_date":x["date"].isoformat(),
                    "reference_date":q["date"].isoformat(),"home":x["home"],"away":x["away"],
                    "xgmind_score":x["score"],"reference_score":q["score"],
                    "score_match":x["score"] == q["score"]}
            override = ADMINISTRATIVE_AWARD_OVERRIDES.get((league, x["date"].isoformat(), x["home"], x["away"]))
            if override and x["score"] == override["played_score"] and q["score"] == override["awarded_score"]:
                item["disagreement_class"] = "ADMINISTRATIVE_AWARD"
                item["administrative_note"] = override["note"]
                item["evidence_url"] = override["evidence"]
            elif not item["score_match"]:
                item["disagreement_class"] = "UNEXPLAINED_SCORE_MISMATCH"
            matched.append(item)
            if not item["score_match"]: score_disagree.append(item)
        unmatched_reference = [q for q in ref if id(q) not in used_ref]
        league_reports[league] = {
            "xgmind_rows":len(xs),"football_charts_reference_rows":len(ref),
            "unique_team_date_matches":len(matched),"score_agreements":sum(x["score_match"] for x in matched),
            "score_disagreements":score_disagree,
            "administrative_award_differences":sum(1 for v in score_disagree if v.get("disagreement_class")=="ADMINISTRATIVE_AWARD"),
            "unexplained_score_disagreements":sum(1 for v in score_disagree if v.get("disagreement_class")!="ADMINISTRATIVE_AWARD"),
            "unmatched_xgmind_rows":len(unmatched),
            "ambiguous_xgmind_rows":ambiguous,"unmatched_reference_rows":max(0,len(ref)-len(used_ref)),
            "sample_unmatched_xgmind":unmatched[:25],
            "sample_unmatched_reference":[{"date":q["date"].isoformat(),"home":q["home"],"away":q["away"],"score":q["score"]} for q in unmatched_reference[:25]],
        }
    # WFD only cross-checks rows it actually documents as English Premier League.
    wfd_pl = []
    for r in wfd_rows:
        if "premierleague" not in norm(r.get("competition_name","")): continue
        if (r.get("country") or "").lower() not in ("england","eng"): continue
        d=parse_day(r.get("date"))
        if not d: continue
        wfd_pl.append({"date":d,"home":team(r.get("home_team")),"away":team(r.get("away_team")),
                       "score":score_pair(r.get("home_goals"),r.get("away_goals"))})
    wfd_index=defaultdict(list)
    for q in wfd_pl: wfd_index[(q["home"],q["away"])].append(q)
    pl_matched=0; pl_score_disagree=[]
    for x in xgm_by_league["Premier League"]:
        c=[q for q in wfd_index[(x["home"],x["away"])] if abs((q["date"]-x["date"]).days)<=1]
        if len(c)==1:
            pl_matched+=1
            if c[0]["score"] != x["score"]:
                pl_score_disagree.append({"match_id":x["match_id"],"date":x["date"].isoformat(),
                    "home":x["home"],"away":x["away"],"xgmind_score":x["score"],"wfd_score":c[0]["score"]})
    report = {
      "schema":"xgmind-independent-results-reconciliation-v1","created_at_utc":started,
      "sources":{
        "football_charts":{"url":URLS["football_charts"],"sha256":hashes["football_charts"],"bytes":len(fc_raw),
          "license":"CC BY 4.0","doi":"10.5281/zenodo.23348754"},
        "world_football_database":{"url":URLS["wfd"],"sha256":hashes["wfd"],"expected_sha256":WFD_EXPECTED_SHA256,
          "bytes":len(wfd_raw),"license":"CC BY 4.0","doi":"10.5281/zenodo.24420784"},
        "xgmind":{"url":URLS["xgmind"],"sha256":hashes["xgmind"],"bytes":len(xg_raw),
          "license_claim":"CC BY 4.0; upstream rights chain still unverified"}
      },
      "limits":["Result/fixture identity only; this does not validate xG values, model accuracy, source rights, or pre-kickoff timestamps.",
        "Date/team candidate matching uses explicit alias dictionary and +/-1 day; no fuzzy matching.",
        "World Football Database cross-check is reported only for rows actually present in its documented Premier League subset."],
      "football_charts_by_league":league_reports,
      "football_charts_season_counts":{league:dict(Counter(r.get("season") for r in refs[league])) for league in TARGETS.values()},
      "xgmind_country_league_counts":dict(Counter(str(r.get("country"))+"|"+str(r.get("league")) for r in xgm)),
      "wfd_premier_league_crosscheck":{"wfd_rows":len(wfd_pl),"xgmind_unique_matches":pl_matched,
        "score_disagreements":pl_score_disagree},
    }
    OUT.mkdir(exist_ok=True)
    (OUT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    print(json.dumps({"report":str(OUT/"report.json"),"football_charts_rows":len(fc),
      "xgmind_rows":len(xgm),"wfd_rows":len(wfd_rows),"by_league":{
        k:{a:v for a,v in x.items() if a not in ("score_disagreements","sample_unmatched_xgmind")}
        for k,x in league_reports.items()},"wfd_pl":report["wfd_premier_league_crosscheck"]},ensure_ascii=False))
if __name__=="__main__": main()
