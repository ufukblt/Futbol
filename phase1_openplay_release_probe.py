#!/usr/bin/env python3
"""Fetch a minimal, checksum-verified OpenPlay v0.1.0 research subset."""
import hashlib, json, os, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime, timezone

RELEASE_BASE = "https://github.com/nlbair/openplay/releases/download/data-v0.1.0"
OUT = Path("openplay_probe")
RAW = OUT / "raw"
RAW.mkdir(parents=True, exist_ok=True)
REQUIRED = [
    "checksums.json", "matches.parquet", "shots.parquet",
    "team_match_stats.parquet", "coverage.csv", "known_gaps.csv",
    "data_issues.csv", "competitions.parquet",
]
def request(url, accept=None):
    req = urllib.request.Request(url, headers={"User-Agent":"Futbol-OpenPlay-Probe/1.0"})
    if accept: req.add_header("Accept", accept)
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()
def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    started = datetime.now(timezone.utc).isoformat()
    try:
        sums_raw = request(f"{RELEASE_BASE}/checksums.json")
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        manifest = {"tag":"data-v0.1.0","status":"BLOCKED_UPSTREAM_ASSET_404",
            "release_url":"https://github.com/nlbair/openplay/releases/tag/data-v0.1.0",
            "checksums_url":f"{RELEASE_BASE}/checksums.json",
            "retrieved_at_utc":started,
            "decision":"No release asset bytes were available. This is an upstream availability block, not a successful data ingest."}
        (OUT / "manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        print(json.dumps(manifest,indent=2))
        return
    sums = json.loads(sums_raw)
    (RAW / "checksums.json").write_bytes(sums_raw)
    missing = [n for n in REQUIRED if n not in sums]
    if missing:
        raise RuntimeError("OPENPLAY_REQUIRED_ASSETS_MISSING:" + ",".join(missing))
    manifest = {"tag":"data-v0.1.0","status":"CHECKSUM_VERIFIED","release_url":"https://github.com/nlbair/openplay/releases/tag/data-v0.1.0",
        "retrieved_at_utc":started,"release_asset_count":len(sums),"files":{}}
    for name in REQUIRED:
        if name == "checksums.json":
            data = sums_raw
        else:
            data = request(f"{RELEASE_BASE}/{name}")
        expected = sums.get(name, {}).get("sha256")
        actual = sha(data)
        if not expected or expected.lower() != actual:
            raise RuntimeError(f"OPENPLAY_SHA256_MISMATCH:{name}:expected={expected}:actual={actual}")
        (RAW / name).write_bytes(data)
        manifest["files"][name] = {"bytes":len(data),"sha256":actual,
            "download_url":f"{RELEASE_BASE}/{name}"}
    OUT.mkdir(exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps({"tag":manifest["tag"],"assets_total":manifest["release_asset_count"],
      "verified_files":manifest["files"]},indent=2))
if __name__ == "__main__":
    main()
