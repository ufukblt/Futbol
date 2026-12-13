"""V64 isolated API and public-artifact adapters with private SHA-256 snapshots."""
from __future__ import annotations
import gzip,hashlib,json,os,random,re,time
from dataclasses import dataclass
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen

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
    def __init__(self,interval=0.): self.interval=max(0.,float(interval)); self.last=0.; self.lock=Lock()
    def wait(self):
        with self.lock:
            delay=self.interval-(time.monotonic()-self.last)
            if delay>0: time.sleep(delay)
            self.last=time.monotonic()
@dataclass
class Snapshot:
    source_id:str; source_record_id:str|None; event_time:str|None; collected_at:str
    kickoff_at:str|None; sha256:str; path:str; pre_kickoff_verified:bool; status:str; manifest_path:str|None=None; storage_permission_basis:str|None=None
class SnapshotStore:
    def __init__(self,root): self.root=Path(root)
    def _write(self,source_id,source_record_id,raw,event_time,kickoff_at,collected_at,storage_allowed,storage_permission_basis):
        if not storage_allowed: raise ProviderError("Storage/retention permission not approved")
        if not isinstance(storage_permission_basis,str) or not storage_permission_basis.strip():
            raise ProviderError("A storage/retention permission reference is required")
        collected_at=collected_at or utc_now()
        ev,ko,cap=parse_aware(event_time),parse_aware(kickoff_at),parse_aware(collected_at)
        pre=bool(ev and cap and ko and ev<=cap<ko)
        digest=hashlib.sha256(raw).hexdigest()
        src=re.sub(r"[^A-Za-z0-9_-]","_",source_id)
        rid=re.sub(r"[^A-Za-z0-9_.-]","_",source_record_id or "UNKNOWN").replace("..","_")
        folder=self.root/src/(cap.date().isoformat() if cap else "unknown-date")
        folder.mkdir(parents=True,exist_ok=True); path=folder/f"{rid}-{digest[:12]}.bin"
        manifest_path=path.with_suffix(".manifest.json")
        manifest={"schema":"v64-provider-snapshot-manifest-v1","source_id":source_id,
                  "source_record_id":source_record_id,"event_time":event_time,
                  "collected_at":collected_at,"kickoff_at":kickoff_at,"sha256":digest,
                  "payload_path":str(path),"pre_kickoff_verified":pre,
                  "status":"VERIFIED_PRE_KICKOFF" if pre else "UNKNOWN",
                  "storage_permission_approved":True,"storage_permission_basis":storage_permission_basis}
        try:
            path.write_bytes(raw)
            manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2),encoding="utf-8")
        except Exception:
            path.unlink(missing_ok=True); manifest_path.unlink(missing_ok=True)
            raise
        return Snapshot(source_id,source_record_id,event_time,collected_at,kickoff_at,digest,str(path),pre,
                        "VERIFIED_PRE_KICKOFF" if pre else "UNKNOWN",str(manifest_path),storage_permission_basis)
    def verify(self,snapshot):
        try:
            manifest=json.loads(Path(snapshot.manifest_path).read_text(encoding="utf-8"))
            raw=Path(snapshot.path).read_bytes()
            digest=hashlib.sha256(raw).hexdigest()
            return bool(digest==snapshot.sha256==manifest.get("sha256")
                        and manifest.get("source_id")==snapshot.source_id
                        and manifest.get("source_record_id")==snapshot.source_record_id
                        and manifest.get("event_time")==snapshot.event_time
                        and manifest.get("collected_at")==snapshot.collected_at
                        and manifest.get("kickoff_at")==snapshot.kickoff_at
                        and manifest.get("pre_kickoff_verified")==snapshot.pre_kickoff_verified
                        and manifest.get("status")==snapshot.status
                        and manifest.get("storage_permission_approved") is True
                        and manifest.get("storage_permission_basis")==snapshot.storage_permission_basis)
        except (OSError,ValueError,TypeError,AttributeError):
            return False
    def save(self,source_id,source_record_id,payload,event_time,kickoff_at,collected_at=None,storage_allowed=False,storage_permission_basis=None):
        raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode()
        return self._write(source_id,source_record_id,raw,event_time,kickoff_at,collected_at,storage_allowed,storage_permission_basis)
    def save_bytes(self,source_id,source_record_id,raw,event_time,kickoff_at,collected_at=None,storage_allowed=False,storage_permission_basis=None):
        return self._write(source_id,source_record_id,bytes(raw),event_time,kickoff_at,collected_at,storage_allowed,storage_permission_basis)
class JsonHttpClient:
    def __init__(self,timeout=20,retries=2,interval=0.,opener=None):
        self.timeout=timeout; self.retries=max(0,retries); self.limiter=RateLimiter(interval); self.opener=opener or urlopen
    def request(self,url,method="GET",headers=None,body=None):
        data=json.dumps(body).encode() if body is not None else None
        request_headers=dict(headers or {})
        if data is not None: request_headers.setdefault("Content-Type","application/json")
        for attempt in range(self.retries+1):
            self.limiter.wait()
            try:
                with self.opener(Request(url,data=data,headers=request_headers,method=method),timeout=self.timeout) as r:
                    raw=r.read(); rh=dict(r.headers)
                    if str(rh.get("Content-Encoding","")).lower()=="gzip": raw=gzip.decompress(raw)
                    return json.loads(raw.decode("utf-8")),r.status,rh
            except HTTPError as e:
                if e.code==429:
                    if attempt<self.retries:
                        raw_retry=e.headers.get("Retry-After") if e.headers else None
                        try: delay=float(raw_retry) if raw_retry is not None else 2**attempt
                        except (TypeError,ValueError):
                            try:
                                retry_at=parsedate_to_datetime(raw_retry)
                                if retry_at.tzinfo is None: retry_at=retry_at.replace(tzinfo=timezone.utc)
                                delay=max(0,(retry_at-datetime.now(timezone.utc)).total_seconds())
                            except (TypeError,ValueError,OverflowError): delay=2**attempt
                        time.sleep(min(max(delay,0),30)); continue
                    raise RateLimitError("HTTP 429") from e
                if e.code>=500 and attempt<self.retries: time.sleep(min(2**attempt+random.random(),10)); continue
                raise ProviderError(f"HTTP {e.code}") from e
            except (URLError,TimeoutError,json.JSONDecodeError,OSError) as e:
                if attempt<self.retries: time.sleep(min(2**attempt+random.random(),10)); continue
                raise ProviderError(type(e).__name__) from e
        raise ProviderError("Request failed")
class ProviderAdapter:
    def __init__(self,source_id,base_url,key_env,header="Authorization",prefix="Bearer ",client=None,interval=1.):
        self.source_id=source_id; self.base_url=base_url.rstrip("/"); self.key_env=key_env
        self.header=header; self.prefix=prefix; self.client=client or JsonHttpClient(interval=interval)
    def fetch(self,path,method="GET",body=None):
        key=os.environ.get(self.key_env)
        if not key: raise ProviderError(f"Credential unavailable: {self.key_env}")
        return self.client.request(self.base_url+path,method,{"Accept":"application/json",self.header:self.prefix+key},body)
class StrikerAPIAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("strikerapi","https://mcp.strikerapi.com/v1","STRIKERAPI_API_KEY","x-api-key","",client,interval=6.)
    def call_tool(self,tool,params):
        if not isinstance(tool,str) or not re.fullmatch(r"[a-z0-9_]+",tool):
            raise ProviderError("Invalid StrikerAPI tool name")
        return self.fetch("/"+tool,"POST",params)
class PitchAPIAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("pitchapi","https://api.pitchapi.dev/v1","PITCHAPI_API_KEY","X-API-KEY","",client,interval=1.)
class APIFootballAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("api_football","https://v3.football.api-sports.io","API_FOOTBALL_KEY","x-apisports-key","",client,interval=1.)
class XGMindLiveAdapter(ProviderAdapter):
    def __init__(self,base_url,client=None): super().__init__("xgmind_live_api",base_url,"XGMIND_API_KEY","Authorization","Bearer ",client,interval=1.)
XGMindAdapter=XGMindLiveAdapter
class OddsRelayAdapter(ProviderAdapter):
    def __init__(self,client=None): super().__init__("oddsrelay","https://api.oddsrelay.io","ODDSRELAY_KEY","x-api-key","",client,interval=1.)
    def fetch(self,path,method="GET",body=None):
        key=os.environ.get(self.key_env)
        if not key: raise ProviderError(f"Credential unavailable: {self.key_env}")
        return self.client.request(self.base_url+path,method,{"Accept":"application/json","Accept-Encoding":"gzip","x-api-key":key},body)
class PublicArtifactAdapter:
    def __init__(self,source_id,opener=None,timeout=60): self.source_id=source_id; self.opener=opener or urlopen; self.timeout=timeout
    def fetch_bytes(self,url):
        try:
            with self.opener(Request(url,headers={"User-Agent":"V64-Research-Audit/1.0"}),timeout=self.timeout) as r:
                return r.read(),r.status,dict(r.headers)
        except (HTTPError,URLError,TimeoutError) as e: raise ProviderError(f"{self.source_id} fetch failed: {type(e).__name__}") from e
    def snapshot(self,store,url,source_record_id,event_time,kickoff_at,collected_at=None,storage_allowed=False,storage_permission_basis=None):
        raw,status,headers=self.fetch_bytes(url)
        snap=store.save_bytes(self.source_id,source_record_id,raw,event_time,kickoff_at,collected_at,storage_allowed,storage_permission_basis)
        return snap,status,headers
class StatsBombOpenDataAdapter(PublicArtifactAdapter):
    def __init__(self,opener=None): super().__init__("statsbomb_open_data",opener)
class XGMindArchiveAdapter(PublicArtifactAdapter):
    def __init__(self,opener=None): super().__init__("xgmind_public_archive",opener)
class ElevenFootyAdapter(PublicArtifactAdapter):
    def __init__(self,opener=None): super().__init__("11footy",opener)
class OpenPlayAdapter(PublicArtifactAdapter):
    def __init__(self,opener=None): super().__init__("openplay",opener)
