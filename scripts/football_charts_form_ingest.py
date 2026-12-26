#!/usr/bin/env python3
"""Fetch Football Charts 2026/27 results for the five target leagues and append snapshots.

Free-key use is restricted to personal/private projects with attribution.
Only finished-result endpoint data is used; provider probabilities are ignored.
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.football-charts.com/api/v1"
SUPABASE_FUNCTION = "https://lkxrcrwvcloqdlwyvbdv.supabase.co/functions/v1/football-charts-form-ingest"
SEASON = "2026-2027"
LEAGUES = [
    ("Premier League", "premier"),
    ("La Liga", "spain1"),
    ("Bundesliga", "germany1"),
    ("Serie A", "italy1"),
    ("Ligue 1", "france1"),
]
ATTRIBUTION = "Data by football-charts.com"
REQUEST_GAP_SECONDS = 1.1
MAX_GET_ATTEMPTS = 4
RETRYABLE_HTTP = {500, 502, 503, 504}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256(value):
    raw = value if isinstance(value, bytes) else canonical(value).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def retry_delay(headers, attempt):
    """Respect numeric Retry-After where supplied; otherwise use bounded backoff."""
    retry_after = headers.get("Retry-After") if headers is not None else None
    if retry_after:
        try:
            return min(max(float(retry_after), 0.0), 30.0)
        except (TypeError, ValueError):
            pass
    return min(float(2 ** attempt), 8.0)


def http_json(url, headers):
    """GET JSON with bounded retries for transient failures; never retry HTTP 429."""
    for attempt in range(MAX_GET_ATTEMPTS):
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                raw = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP_{response.status}:{url}")
                return json.loads(raw.decode("utf-8")), raw
        except urllib.error.HTTPError as exc:
            detail = exc.read(1000).decode("utf-8", "replace")
            if exc.code in RETRYABLE_HTTP and attempt + 1 < MAX_GET_ATTEMPTS:
                delay = retry_delay(exc.headers, attempt)
                print(f"Transient HTTP {exc.code}; retrying in {delay:.1f}s", file=sys.stderr)
                time.sleep(delay)
                continue
            raise RuntimeError(f"HTTP_{exc.code}:{url}:{detail}") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt + 1 < MAX_GET_ATTEMPTS:
                delay = retry_delay({}, attempt)
                print(f"Transient network error; retrying in {delay:.1f}s", file=sys.stderr)
                time.sleep(delay)
                continue
            raise RuntimeError(f"NETWORK_ERROR:{url}:{exc}") from exc
    raise RuntimeError(f"GET_RETRIES_EXHAUSTED:{url}")


def parse_score(value, label):
    if not isinstance(value, str) or ":" not in value:
        raise ValueError(f"{label}_SCORE_MISSING_OR_INVALID:{value!r}")
    left, right = value.split(":", 1)
    if not left.strip().isdigit() or not right.strip().isdigit():
        raise ValueError(f"{label}_SCORE_INVALID:{value!r}")
    home, away = int(left.strip()), int(right.strip())
    if not (0 <= home <= 30 and 0 <= away <= 30):
        raise ValueError(f"{label}_SCORE_OUT_OF_RANGE:{value!r}")
    return home, away


def parse_optional_ht(value):
    if value is None:
        return None, None
    try:
        return parse_score(value, "HT")
    except ValueError:
        return None, None


def main():
    api_key = os.environ.get("FOOTBALL_CHARTS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("MISSING_GITHUB_SECRET_FOOTBALL_CHARTS_API_KEY")
    oidc_url = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL", "")
    oidc_request_token = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "")
    if not oidc_url or not oidc_request_token:
        raise SystemExit("GITHUB_OIDC_NOT_AVAILABLE")
    auth_headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json", "User-Agent": "Futbol-Form-Pipeline/1.0"}
    league_batches = []
    total_matches = 0
    for index, (league_name, league_code) in enumerate(LEAGUES):
        if index:
            time.sleep(REQUEST_GAP_SECONDS)
        url = f"{API_BASE}/leagues/{league_code}/results/?season={urllib.parse.quote(SEASON)}"
        response, _ = http_json(url, auth_headers)
        if response.get("league") != league_code or response.get("season") != SEASON:
            raise SystemExit(f"LEAGUE_SEASON_MISMATCH:{league_code}:{response.get('league')}:{response.get('season')}")
        matches = response.get("matches")
        if not isinstance(matches, list) or not matches:
            raise SystemExit(f"NO_MATCH_RESULTS:{league_code}")
        seen_ids = set()
        for match in matches:
            if not isinstance(match, dict):
                raise SystemExit(f"INVALID_MATCH_OBJECT:{league_code}")
            match_id = match.get("id")
            if match_id is None:
                raise SystemExit(f"MISSING_PROVIDER_MATCH_ID:{league_code}")
            match_id = str(match_id)
            if match_id in seen_ids:
                raise SystemExit(f"DUPLICATE_PROVIDER_MATCH_ID:{league_code}:{match_id}")
            seen_ids.add(match_id)
            if not match.get("homeTeam") or not match.get("awayTeam"):
                raise SystemExit(f"MISSING_TEAM:{league_code}:{match_id}")
            parse_score(match.get("score"), f"{league_code}:{match_id}")
            kickoff = match.get("kickoff_utc")
            if not isinstance(kickoff, str) or not kickoff.endswith("Z"):
                raise SystemExit(f"MISSING_UTC_KICKOFF:{league_code}:{match_id}")
            try:
                kickoff_dt = dt.datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
            except ValueError as exc:
                raise SystemExit(f"INVALID_KICKOFF:{league_code}:{match_id}") from exc
            if kickoff_dt.tzinfo is None:
                raise SystemExit(f"NAIVE_KICKOFF:{league_code}:{match_id}")
            if kickoff_dt >= dt.datetime.now(dt.timezone.utc):
                raise SystemExit(f"RESULT_NOT_PAST_KICKOFF:{league_code}:{match_id}")
            parse_optional_ht(match.get("ht_result"))
        league_batches.append({
            "league": league_name,
            "league_code": league_code,
            "season": SEASON,
            "source_url": response.get("source_url") or f"https://www.football-charts.com/leagues/{league_code}?ref=api",
            "attribution": ATTRIBUTION,
            "source_snapshot_sha256": sha256(response),
            "raw_response": response,
            "matches": [{"raw_match": m, "match_payload_sha256": sha256(m)} for m in matches],
        })
        total_matches += len(matches)
        print(f"{league_name}: {len(matches)} completed results; snapshot={sha256(response)}")
    observed_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    body = {
        "schema": "football-charts-results-v1",
        "season": SEASON,
        "observed_at_utc": observed_at,
        "attribution": ATTRIBUTION,
        "leagues": league_batches,
    }
    oidc_req = urllib.request.Request(
        oidc_url + ("&" if "?" in oidc_url else "?") + urllib.parse.urlencode({"audience": "supabase-football-charts-form-ingest"}),
        headers={"Authorization": f"Bearer {oidc_request_token}", "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(oidc_req, timeout=30) as response:
        oidc = json.loads(response.read().decode("utf-8"))
    github_token = oidc.get("value")
    if not github_token:
        raise SystemExit("GITHUB_OIDC_TOKEN_MISSING")
    request_body = canonical(body).encode("utf-8")
    post = urllib.request.Request(
        SUPABASE_FUNCTION,
        data=request_body,
        headers={"Authorization": f"Bearer {github_token}", "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    # Do not automatically retry the append-only POST: an ambiguous timeout must
    # be reconciled against the source snapshot hash before any second submission.
    try:
        with urllib.request.urlopen(post, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
            print(json.dumps({"total_matches": total_matches, "observed_at_utc": observed_at, "ingest_result": result}, ensure_ascii=False))
            if response.status != 200 or result.get("status") != "FOOTBALL_CHARTS_RESULTS_INGESTED":
                raise SystemExit("INGEST_NOT_CONFIRMED")
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", "replace")
        raise SystemExit(f"SUPABASE_INGEST_HTTP_{exc.code}:{detail}") from exc


if __name__ == "__main__":
    main()
