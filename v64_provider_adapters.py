"""Source-isolated HTTP adapters and permission-gated SHA-256 snapshots."""
from __future__ import annotations
import hashlib, json, os, random, re, time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

def parse_aware(value):
    if not isinstance(value,str) or not value.strip(): return None
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
        return d if d.tzinfo and d.utcoffset() is not None else None
    except ValueError: return None

def utc_now(): return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
class ProviderError(RuntimeError): pass
class RateLimitError(ProviderError): pass
class RateLimiter:
    def __init__(self,interval=0.0): self.interval=max(0,float(interval)); self.last=0.; self.lock=Lock()
    def wait(self):
        with self.lock:
            delay=self.interval-(time.monotonic()-self.last)
            if delay>0: time.sleep(delay)
            self.last=time.monotonic()
@dataclass
class Snapshot:
    source_id:str; source_record_id:str|None; event_time:str|None; collected_at:str
    kickoff_at:str|None; sha256:str; path:str; pre_kickoff_verified:bool; status:str
class SnapshotStore:
    def __init__(self,root): self.root=Path(root)
    def save(self,source_id,source_record_id,payload,event_time,kickoff_at,collected_at=None,storage_allowed=False):
        if not storage_allowed: raise ProviderError("Storage/retention permission not approved")
        collected_at=collected_at or utc_now()
        ev,ko,cap=parse_aware(event_time),parse_aware(kickoff_at),parse_aware(collected_at)
        pre=bool(ev and ko and cap and ev<=ko and cap<=ko)
        raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode()
        digest=hashlib.sha256(raw).hexdigest()
        src=re.sub(r"[^A-Za-z0-9_-]","_",source_id)
        rid=re.sub(r"[^A-Za-z0-9_.-]","_",source_record_id or "UNKNOWN").replace("..","_")
        folder=self.root/src/(cap.date().isoformat() if cap else "unknown-date")
        folder.mkdir(parents=True,exist_ok=True); path=folder/f"{rid}-{digest[:12]}.json"; path.write_bytes(raw)
        return Snapshot(source_id,source_record_id,event_time,collected_at,kickoff_at,digest,str(path),pre,
                        "VERIFIED_PRE_KICKOFF" if pre else "UNKNOWN")
class JsonHttpClient:
    def __init__(self,timeout=20,retries=2,interval=0.,opener=None):
        self.timeout=timeout; self.retries=max(0,retries); self.limiter=RateLimiter(interval); self.opener=opener or urlopen
    def request(self,url,method="GET",headers=None,body=None):
        data=json.dumps(body).encode() if body is not None else None
        for attempt in range(self.retries+1):
            self.limiter.wait()
            try:
                with self.opener(Request(url,data=data,headers=headers or {},method=method),timeout=self.timeout) as r:
                    return json.loads(r.read().decode("utf-8")),r.status,dict(r.headers)
            except HTTPError as e:
                if e.code==429:
                    if attempt<self.retries:
                        try: wait=float(e.headers.get("Retry-After",2**attempt))
                        except (TypeError,ValueError): wait=2**attempt
                        time.sleep(min(max(wait,0),30)); continue
                    raise RateLimitError("HTTP 429") from e
                if e.code>=500 and attempt<self.retries: time.sleep(min(2**attempt+random.random(),10)); continue
                raise ProviderError(f"HTTP {e.code}") from e
            except (URLError,TimeoutError,json.JSONDecodeError) as e:
                if attempt<self.retries: time.sleep(min(2**attempt+random.random(),10)); continue
                raise ProviderError(type(e).__name__) from e
        raise ProviderError("Request failed")
class ProviderAdapter:
    def __init__(self,source_id,base_url,key_env,header="Authorization",prefix="Bearer ",client=None):
        self.source_id=source_id; self.base_url=base_url.rstrip("/"); self.key_env=key_env
        self.header=header; self.prefix=prefix; self.client=client or JsonHttpClient()
    def fetch(self,path,method="GET",body=None):
        key=os.environ.get(self.key_env)
        if not key: raise ProviderError(f"Credential unavailable: {self.key_env}")
        return self.client.request(self.base_url+path,method,{"Accept":"application/json",self.header:self.prefix+key},body)
class StrikerAPIAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("strikerapi","https://mcp.strikerapi.com/v1","STRIKERAPI_API_KEY","x-api-key","",client)
    def call_tool(self,tool,params): return self.fetch("/"+tool,"POST",params)
class PitchAPIAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("pitchapi","https://api.pitchapi.dev/v1","PITCHAPI_API_KEY","X-API-KEY","",client)
class APIFootballAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("api_football","https://v3.football.api-sports.io","API_FOOTBALL_KEY","x-apisports-key","",client)
class XGMindAdapter(ProviderAdapter):
    def __init__(self,base_url,client=None): super().__init__("xgmind_live_api",base_url,"XGMIND_API_KEY","Authorization","Bearer ",client)
