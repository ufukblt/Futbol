#!/usr/bin/env python3
import hashlib, json, os, re, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import pandas as pd
from openplay._data import fetch
OUT=Path(os.environ.get('AUDIT_OUT','provider_audit')); OUT.mkdir(parents=True,exist_ok=True)
report={'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),'openplay':{'status':'NOT_RUN'},'football_charts':{'status':'NOT_RUN'}}
def digest(path):
 h=hashlib.sha256();
 with open(path,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
 return h.hexdigest()
# OpenPlay: attempt through the publisher-maintained reader; record HTTP/asset failure without suppressing the other source audit.
try:
 sums=json.loads(fetch('checksums.json').read_text())
 report['openplay']['checksums_entries']=len(sums)
 wanted=['coverage.csv','known_gaps.csv','data_issues.csv','matches.parquet','shots.parquet','team_match_stats.parquet','competitions.parquet','teams.parquet']
 downloaded=[]
 for name in wanted:
  try:
   src=fetch(name); got=digest(src); expected=sums.get(name,{}).get('sha256')
   if not expected or got!=expected: raise ValueError(f'published checksum mismatch or missing: {name}')
   dst=OUT/name; dst.write_bytes(src.read_bytes()); downloaded.append({'name':name,'bytes':dst.stat().st_size,'sha256':got})
  except Exception as e:
   report['openplay'].setdefault('file_errors',[]).append({'name':name,'error':str(e)[:500]})
   break
 report['openplay']['status']='FILES_VERIFIED' if len(downloaded)==len(wanted) else 'PARTIAL_OR_BLOCKED'
 report['openplay']['files']=downloaded
 if (OUT/'coverage.csv').exists():
  d=pd.read_csv(OUT/'coverage.csv'); report['openplay']['coverage']={'rows':len(d),'columns':list(d.columns),'records':d.head(5).where(pd.notna(d.head(5)),None).to_dict('records')}
 for name in ['matches.parquet','shots.parquet','team_match_stats.parquet']:
  p=OUT/name
  if p.exists():
   d=pd.read_parquet(p); report['openplay'].setdefault('tables',{})[name]={'rows':len(d),'columns':list(d.columns)}
except Exception as e:
 report['openplay']['status']='BLOCKED'; report['openplay']['error']=str(e)[:1000]
# Football Charts: retrieve public coverage CSV from the no-key xG coverage page, discover the actual published href rather than guessing.
class Links(HTMLParser):
 def __init__(self): super().__init__(); self.hrefs=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   d=dict(attrs); h=d.get('href','')
   if h: self.hrefs.append(h)
try:
 req=urllib.request.Request('https://www.football-charts.com/xg-data',headers={'User-Agent':'Mozilla/5.0 (compatible; football-model-audit/1.0)'})
 with urllib.request.urlopen(req,timeout=45) as r: html=r.read(); final_url=r.geturl()
 parser=Links(); parser.feed(html.decode('utf-8','replace'))
 candidates=[]
 for h in parser.hrefs:
  if 'coverage' in h.lower() or ('.csv' in h.lower() and ('league' in h.lower() or 'xg' in h.lower())):
   from urllib.parse import urljoin
   u=urljoin(final_url,h)
   if u not in candidates: candidates.append(u)
 report['football_charts'].update({'page_status':'FETCHED','page_url':final_url,'page_sha256':hashlib.sha256(html).hexdigest(),'candidate_links':candidates[:30]})
 csv_ok=False
 for u in candidates:
  try:
   with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r: data=r.read(); ctype=r.headers.get('Content-Type','')
   if b',' in data[:1000] and (b'season' in data[:1000].lower() or 'csv' in ctype.lower()):
    p=OUT/'football_charts_xg_coverage.csv'; p.write_bytes(data); d=pd.read_csv(p)
    targets={'premier league':['premier league'],'laliga':['laliga','la liga'],'bundesliga':['bundesliga'],'serie a':['serie a'],'ligue 1':['ligue 1']}\n    league_col=next((x for x in d.columns if x.lower()=='league'),None)\n    season_col=next((x for x in d.columns if x.lower()=='season'),None)\n    selected=[]\n    if league_col and season_col:\n     for label,aliases in targets.items():\n      mask=d[league_col].astype(str).str.casefold().apply(lambda z:any(a in z for a in aliases))\n      selected.extend(d.loc[mask].to_dict('records'))\n    report['football_charts'].update({'status':'CSV_DOWNLOADED','csv_url':u,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rows':len(d),'columns':list(d.columns),'five_league_season_rows':selected,'sample':d.head(5).where(pd.notna(d.head(5)),None).to_dict('records')}); csv_ok=True; break
  except Exception as e: report['football_charts'].setdefault('candidate_errors',[]).append({'url':u,'error':str(e)[:300]})
 if not csv_ok: report['football_charts']['status']='PAGE_ONLY_CSV_LINK_NOT_RESOLVED'
except Exception as e:
 report['football_charts']['status']='BLOCKED'; report['football_charts']['error']=str(e)[:1000]
(OUT/'provider_audit_summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str))
print(json.dumps(report,ensure_ascii=False,indent=2))