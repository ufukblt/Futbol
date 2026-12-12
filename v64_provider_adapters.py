"""V64 isolated provider transport and immutable snapshot primitives.

Credentials are read only from environment variables. Raw payloads should be
written only to a private, provider-compliant storage location.
"""
from __future__ import annotations
import hashlib, json, os, random, time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def parse_aware(value: Any):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None and dt.utcoffset() is not None else None
    except ValueError:
        return None

class ProviderError(RuntimeError): pass
class RateLimitError(ProviderError): pass

class RateLimiter:
    def __init__(self, min_interval_seconds: float = 0.0):
        self.min_interval = max(0.0, float(min_interval_seconds))
        self._last = 0.0
        self._lock = Lock()
    def wait(self):
        with self._lock:
            delay = self.min_interval - (time.monotonic() - self._last)
            if delay > 0: time.sleep(delay)
            self._last = time.monotonic()

@dataclass
class Snapshot:
    source_id: str
    source_record_id: str | None
    event_time: str | None
    collected_at: str
    kickoff_at: str | None
    sha256: str
    path: str
    pre_kickoff_verified: bool
    status: str

class SnapshotStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
    def save(self, source_id: str, source_record_id: str | None, payload: Any,
             event_time: str | None, kickoff_at: str | None,
             collected_at: str | None = None, storage_allowed: bool = False) -> Snapshot:
        if not storage_allowed:
            raise ProviderError("Storage blocked: provider storage/retention permission is not approved.")
        collected_at = collected_at or utc_now()
        ev, ko, cap = parse_aware(event_time), parse_aware(kickoff_at), parse_aware(collected_at)
        pre = bool(ev and ko and cap and ev <= ko and cap <= ko)
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        day = cap.date().isoformat() if cap else "unknown-date"
        safe_id = (source_record_id or "UNKNOWN").replace("/", "_").replace("..", "_")
        folder = self.root / source_id / day
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{safe_id}-{digest[:12]}.json"
        path.write_bytes(raw)
        return Snapshot(source_id, source_record_id, event_time, collected_at, kickoff_at,
                        digest, str(path), pre, "VERIFIED_PRE_KICKOFF" if pre else "UNKNOWN_OR_POST_KICKOFF")

class JsonHttpClient:
    def __init__(self, timeout: int = 20, retries: int = 2, min_interval_seconds: float = 0.0,
                 opener: Callable | None = None):
        self.timeout, self.retries = timeout, max(0, retries)
        self.limiter = RateLimiter(min_interval_seconds)
        self.opener = opener or urlopen
    def request(self, url: str, method: str = "GET", headers: dict | None = None,
                body: dict | None = None):
        data = json.dumps(body).encode() if body is not None else None
        last_error = None
        for attempt in range(self.retries + 1):
            self.limiter.wait()
            req = Request(url, data=data, headers=dict(headers or {}), method=method)
            try:
                with self.opener(req, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8")), response.status, dict(response.headers)
            except HTTPError as exc:
                if exc.code == 429:
                    last_error = RateLimitError("HTTP 429 rate limit")
                    if attempt < self.retries:
                        try: delay = float(exc.headers.get("Retry-After", 2 ** attempt))
                        except (TypeError, ValueError): delay = 2 ** attempt
                        time.sleep(min(max(delay, 0), 30)); continue
                    raise last_error
                if exc.code >= 500 and attempt < self.retries:
                    time.sleep(min(2 ** attempt + random.random(), 10)); continue
                raise ProviderError(f"Provider HTTP {exc.code}") from exc
            except (URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(min(2 ** attempt + random.random(), 10)); continue
                raise ProviderError(f"Provider transport/JSON failure: {type(exc).__name__}") from exc
        raise ProviderError(f"Provider request failed: {type(last_error).__name__}")

class ProviderAdapter:
    def __init__(self, source_id: str, base_url: str, key_env: str,
                 auth_header: str = "Authorization", auth_prefix: str = "Bearer ",
                 client: JsonHttpClient | None = None):
        self.source_id, self.base_url, self.key_env = source_id, base_url.rstrip("/"), key_env
        self.auth_header, self.auth_prefix = auth_header, auth_prefix
        self.client = client or JsonHttpClient()
    def fetch(self, path: str, method: str = "GET", body: dict | None = None):
        key = os.environ.get(self.key_env)
        if not key: raise ProviderError(f"Credential unavailable: set {self.key_env} in private secret storage.")
        headers = {"Accept": "application/json", self.auth_header: self.auth_prefix + key}
        return self.client.request(self.base_url + path, method, headers, body)

class StrikerAPIAdapter(ProviderAdapter):
    def __init__(self, client=None):
        super().__init__("strikerapi", "https://mcp.strikerapi.com/v1", "STRIKERAPI_API_KEY",
                         "x-api-key", "", client)
    def call_tool(self, tool: str, params: dict):
        return self.fetch("/" + tool, "POST", params)

class PitchAPIAdapter(ProviderAdapter):
    def __init__(self, client=None):
        super().__init__("pitchapi", "https://api.pitchapi.dev/v1", "PITCHAPI_API_KEY",
                         "X-API-KEY", "", client)

class APIFootballAdapter(ProviderAdapter):
    def __init__(self, client=None):
        super().__init__("api_football", "https://v3.football.api-sports.io", "API_FOOTBALL_KEY",
                         "x-apisports-key", "", client)

class XGMindAdapter(ProviderAdapter):
    def __init__(self, base_url: str, client=None):
        super().__init__("xgmind_live_api", base_url, "XGMIND_API_KEY", "Authorization", "Bearer ", client)
