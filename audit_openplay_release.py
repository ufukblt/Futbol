#!/usr/bin/env python3
import hashlib, json, os, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import pandas as pd
from openplay._data import fetch
OUT=Path(os.environ.get('AUDIT_OUT','provider_audit')); OUT.mkdir(parents=True,exist_ok=True)
report={'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),'openplay':{'status':'NOT_RUN'},'football_charts':{'status':'NOT_RUN'}}
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
 return h.hexdigest()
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
  d=pd.read_csv(OUT/'coverage.csv')
  report['openplay']['coverage']={'rows':len(d),'columns':list(d.columns)}
 tables={}
 for name in ['matches.parquet','shots.parquet','team_match_stats.parquet']:
  p=OUT/name
  if p.exists():
   d=pd.read_parquet(p)
   tables[name]=d
   report['openplay'].setdefault('tables',{})[name]={'rows':len(d),'columns':list(d.columns)}
 target={'eng':'Premier League','esp':'La Liga','ita':'Serie A','ger':'Bundesliga','fra':'Ligue 1'}
 if 'matches.parquet' in tables and 'shots.parquet' in tables and 'team_match_stats.parquet' in tables:
  m=tables['matches.parquet']; sh=tables['shots.parquet']; tm=tables['team_match_stats.parquet']
  cov=pd.read_csv(OUT/'coverage.csv') if (OUT/'coverage.csv').exists() else pd.DataFrame()
  gaps=pd.read_csv(OUT/'known_gaps.csv') if (OUT/'known_gaps.csv').exists() else pd.DataFrame()
  issues=pd.read_csv(OUT/'data_issues.csv') if (OUT/'data_issues.csv').exists() else pd.DataFrame()
  leagues={}
  for code,label in target.items():
   lm=m[m.comp==code]; ls=sh[sh.comp==code]; lt=tm[tm.comp==code]
   lc=cov[cov.comp==code] if 'comp' in cov else pd.DataFrame()
   lg=gaps[gaps.comp==code] if 'comp' in gaps else pd.DataFrame()
   li=issues[issues.comp==code] if 'comp' in issues else pd.DataFrame()
   leagues[label]={
    'matches':int(len(lm)),
    'unique_match_ids':int(lm.match_id.nunique()) if 'match_id' in lm else None,
    'duplicate_comp_season_match_ids':int(lm.duplicated(['comp','season','match_id']).sum()) if {'comp','season','match_id'}.issubset(lm.columns) else None,
    'seasons':sorted(str(v) for v in lm.season.dropna().unique()) if 'season' in lm else [],
    'shots':int(len(ls)),
    'shots_with_xg':int(ls.xg.notna().sum()) if 'xg' in ls else None,
    'shots_missing_xg':int(ls.xg.isna().sum()) if 'xg' in ls else None,
    'penalty_shots':int(ls.penalty.fillna(False).astype(bool).sum()) if 'penalty' in ls else None,
    'shootout_shots':int(ls.is_shootout.fillna(False).astype(bool).sum()) if 'is_shootout' in ls else None,
    'team_match_rows':int(len(lt)),
    'team_xg_nonnull':int(lt.xg.notna().sum()) if 'xg' in lt else None,
    'team_xga_nonnull':int(lt.xg_against.notna().sum()) if 'xg_against' in lt else None,
    'team_npxg_nonnull':int(lt.npxg.notna().sum()) if 'npxg' in lt else None,
    'team_npxga_nonnull':int(lt.npxg_against.notna().sum()) if 'npxg_against' in lt else None,
    'coverage_rows':int(len(lc)),
    'known_gap_rows':int(len(lg)),
    'known_issue_rows':int(len(li))
   }
  report['openplay']['five_league_aggregate']=leagues
  report['openplay']['five_league_totals']={
   'matches':int(sum(v['matches'] for v in leagues.values())),
   'shots':int(sum(v['shots'] for v in leagues.values())),
   'team_match_rows':int(sum(v['team_match_rows'] for v in leagues.values())),
   'known_gap_rows':int(sum(v['known_gap_rows'] for v in leagues.values())),
   'known_issue_rows':int(sum(v['known_issue_rows'] for v in leagues.values()))
  }
  report['openplay']['validation']={
   'unique_match_ids_within_comp_season':all(v['duplicate_comp_season_match_ids']==0 for v in leagues.values()),
   'shot_xg_field_present':'xg' in sh.columns,
   'team_xga_field_present':'xg_against' in tm.columns,
   'raw_rows_committed':False
  }
except Exception as e:
 report['openplay']['status']='BLOCKED'; report['openplay']['error']=str(e)[:1000]
class Links(HTMLParser):
 def __init__(self): super().__init__(); self.hrefs=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   h=dict(attrs).get('href','')
   if h: self.hrefs.append(h)
try:
 req=urllib.request.Request('https://www.football-charts.com/xg-data',headers={'User-Agent':'Mozilla/5.0 (compatible; football-model-audit/1.0)'})
 with urllib.request.urlopen(req,timeout=45) as r: html=r.read(); final_url=r.geturl()
 parser=Links(); parser.feed(html.decode('utf-8','replace'))
 from urllib.parse import urljoin
 candidates=[]
 for h in parser.hrefs:
  if 'coverage' in h.lower() or ('.csv' in h.lower() and ('league' in h.lower() or 'xg' in h.lower())):
   u=urljoin(final_url,h)
   if u not in candidates: candidates.append(u)
 report['football_charts'].update({'page_status':'FETCHED','page_url':final_url,'page_sha256':hashlib.sha256(html).hexdigest(),'candidate_links':candidates[:30]})
 csv_ok=False
 for u in candidates:
  try:
   with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r: data=r.read(); ctype=r.headers.get('Content-Type','')
   if b',' not in data[:1000] or not (b'season' in data[:1000].lower() or 'csv' in ctype.lower()): continue
   p=OUT/'football_charts_xg_coverage.csv'; p.write_bytes(data); d=pd.read_csv(p)
   league_col=next((x for x in d.columns if x.lower()=='league'),None)
   season_col=next((x for x in d.columns if x.lower()=='season'),None)
   selected=[]
   target_pairs={'England':'Premier League','Spain':'LaLiga','Germany':'Bundesliga','Italy':'Serie A','France':'Ligue 1'}
   country_col=next((x for x in d.columns if x.lower()=='country'),None)
   selected=[]
   if league_col and season_col and country_col:
    for country, league in target_pairs.items():
     mask=(d[country_col].astype(str).str.casefold()==country.casefold()) & (d[league_col].astype(str).str.casefold()==league.casefold())
     selected.extend(d.loc[mask].to_dict('records'))
   else:
    raise ValueError(f'exact mapping requires country, league and season columns; got {list(d.columns)}')
   report['football_charts'].update({'status':'CSV_DOWNLOADED','csv_url':u,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rows':len(d),'columns':list(d.columns),'league_column':league_col,'season_column':season_col,'five_league_season_rows':selected,'sample':d.head(5).where(pd.notna(d.head(5)),None).to_dict('records')})
   csv_ok=True
   break
  except Exception as e:
   report['football_charts'].setdefault('candidate_errors',[]).append({'url':u,'error':str(e)[:300]})
 if not csv_ok: report['football_charts']['status']='PAGE_ONLY_CSV_LINK_NOT_RESOLVED'
except Exception as e:
 report['football_charts']['status']='BLOCKED'; report['football_charts']['error']=str(e)[:1000]
md=['# OpenPlay and provider aggregate audit','',f"Retrieved UTC: {report['retrieved_at_utc']}",'','## OpenPlay status',report['openplay'].get('status','UNKNOWN')]
if report['openplay'].get('error'):
 md.append('Error: '+str(report['openplay']['error']))
md.append('')
for league,row in report['openplay'].get('five_league_aggregate',{}).items():
 md.append(f"- {league}: {row['matches']} matches; {row['shots']} shots; {row['shots_with_xg']} shots with xG; {row['team_match_rows']} team-match rows; xGA rows {row['team_xga_nonnull']}; known gaps {row['known_gap_rows']}; issues {row['known_issue_rows']}.")
md += ['', '## Verified OpenPlay files']
for item in report['openplay'].get('files',[]):
 md.append(f"- {item['name']}: {item['bytes']} bytes; SHA-256 {item['sha256']}.")
md += ['', '## Football Charts 2026/27 coverage']
coverage_rows=report['football_charts'].get('five_league_season_rows',[])
current_rows=[x for x in coverage_rows if str(x.get('season'))=='2026-2027']
md += ['| League | Results | Both xG | Closing 1X2 | Both xG + odds |','|---|---:|---:|---:|---:|']
for row in current_rows:
 md.append(f"| {row.get('league')} | {row.get('results')} | {row.get('both_xg')} | {row.get('closing_1x2')} | {row.get('both_xg_and_closing_1x2')} |")
md += ['', 'Football Charts match-level xG is paid-plan data; the free CSV is coverage evidence only. Underlying xG provider models are not disclosed per league.', '', '## Rights and timing caveats',
       '- OpenPlay release attribution: OpenPlay (Noah Bair), CC BY 4.0.',
       '- Upstream WhoScored provenance/right chain remains unresolved.',
       '- Historical events and xG are post-match and cannot be used for same-fixture pre-kickoff features.',
       '- Raw files are not committed; only aggregate report and hashes are retained.',
       '', '## Football Charts status', report['football_charts'].get('status',report['football_charts'].get('page_status','UNKNOWN'))]
(OUT/'provider_audit_summary.md').write_text('\\n'.join(md)+'\\n')
(OUT/'provider_audit_summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str))
print(json.dumps(report,ensure_ascii=False,indent=2))