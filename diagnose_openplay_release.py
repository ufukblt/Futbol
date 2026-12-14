#!/usr/bin/env python3
import json, urllib.request, urllib.error
from datetime import datetime, timezone

repo = "nlbair/openplay"
tag = "data-v0.1.0"
urls = {
    "release_api": f"https://api.github.com/repos/{repo}/releases/tags/{tag}",
    "release_page": f"https://github.com/{repo}/releases/tag/{tag}",
    "checksums_asset": f"https://github.com/{repo}/releases/download/{tag}/checksums.json",
    "sha256sums_asset": f"https://github.com/{repo}/releases/download/{tag}/SHA256SUMS.txt",
    "raw_tag_readme": f"https://raw.githubusercontent.com/{repo}/{tag}/README.md",
}
out = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "repo": repo, "tag": tag, "checks": {}}
for name, url in urls.items():
    req = urllib.request.Request(url, headers={"User-Agent": "football-model-release-diagnostic/1.0", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read(4096)
            out["checks"][name] = {"status": r.status, "final_url": r.geturl(), "content_type": r.headers.get("Content-Type"), "bytes_sampled": len(body), "sample_prefix": body[:160].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        body = e.read(1000)
        out["checks"][name] = {"status": e.code, "final_url": e.geturl(), "body": body.decode("utf-8", "replace")[:500]}
    except Exception as e:
        out["checks"][name] = {"error": repr(e)}
print(json.dumps(out, ensure_ascii=False, indent=2))
