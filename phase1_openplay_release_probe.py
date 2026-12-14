#!/usr/bin/env python3
"""Fetch a minimal, checksum-verified OpenPlay v0.1.0 research subset."""
import hashlib, json, os, urllib.request
from pathlib import Path
from datetime import datetime, timezone

API = "https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0"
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
    token = os.getenv("GITHUB_TOKEN")
    if token: req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()
def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    started = datetime.now(timezone.utc).isoformat()
    release_raw = request(API, "application/vnd.github+json")
    release = json.loads(release_raw)
    if release.get("tag_name") != "data-v0.1.0":
        raise RuntimeError("OPENPLAY_RELEASE_TAG_MISMATCH")
    assets = {a["name"]: a for a in release.get("assets", [])}
    missing = [n for n in REQUIRED if n not in assets]
    if missing:
        raise RuntimeError("OPENPLAY_REQUIRED_ASSETS_MISSING:" + ",".join(missing))
    sums_raw = request(assets["checksums.json"]["browser_download_url"])
    sums = json.loads(sums_raw)
    (RAW / "checksums.json").write_bytes(sums_raw)
    manifest = {"tag":release["tag_name"],"release_url":release.get("html_url"),
        "published_at":release.get("published_at"),"retrieved_at_utc":started,
        "release_asset_count":len(assets),"files":{}}
    for name in REQUIRED:
        if name == "checksums.json":
            data = sums_raw
        else:
            data = request(assets[name]["browser_download_url"])
        expected = sums.get(name, {}).get("sha256")
        actual = sha(data)
        if not expected or expected.lower() != actual:
            raise RuntimeError(f"OPENPLAY_SHA256_MISMATCH:{name}:expected={expected}:actual={actual}")
        (RAW / name).write_bytes(data)
        manifest["files"][name] = {"bytes":len(data),"sha256":actual,
            "asset_id":assets[name]["id"],"download_count":assets[name].get("download_count")}
    OUT.mkdir(exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps({"tag":manifest["tag"],"assets_total":manifest["release_asset_count"],
      "verified_files":manifest["files"]},indent=2))
if __name__ == "__main__":
    main()
