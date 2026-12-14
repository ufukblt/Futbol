#!/usr/bin/env python3
import hashlib, json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from openplay._data import fetch, available_files

OUT = Path(os.environ.get('AUDIT_OUT', 'provider_audit'))
OUT.mkdir(parents=True, exist_ok=True)
wanted = ['checksums.json','coverage.csv','known_gaps.csv','data_issues.csv','matches.parquet','shots.parquet','team_match_stats.parquet','competitions.parquet','teams.parquet']
manifest = {'source':'OpenPlay','tag':'data-v0.1.0','retrieved_at_utc':datetime.now(timezone.utc).isoformat(),'files':[]}
for name in wanted:
    p = fetch(name)
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    sums = json.loads(fetch('checksums.json').read_text())
    expected = sums.get(name,{}).get('sha256')
    if name != 'checksums.json' and expected and digest != expected:
        raise SystemExit(f'checksum mismatch: {name}')
    manifest['files'].append({'name':name,'bytes':p.stat().st_size,'sha256':digest,'published_sha256':expected})
    if name != 'checksums.json':
        target = OUT / name
        target.write_bytes(p.read_bytes())

def csv_summary(name):
    p=OUT/name
    d=pd.read_csv(p)
    return {'rows':int(len(d)),'columns':list(d.columns),'sample':d.head(3).where(pd.notna(d.head(3)),None).to_dict('records')}
coverage = pd.read_csv(OUT/'coverage.csv')
matches = pd.read_parquet(OUT/'matches.parquet')
shots = pd.read_parquet(OUT/'shots.parquet')
teams = pd.read_parquet(OUT/'team_match_stats.parquet')
summary = {'manifest':manifest,'coverage':csv_summary('coverage.csv'),'known_gaps':csv_summary('known_gaps.csv'),'data_issues':csv_summary('data_issues.csv'),'tables':{},'five_league_coverage_rows':[]}
for name,df in [('matches',matches),('shots',shots),('team_match_stats',teams)]:
    summary['tables'][name]={'rows':int(len(df)),'columns':list(df.columns)}
comp_col = next((c for c in coverage.columns if c.lower() in ('competition','comp','league','competition_name')),None)
season_col = next((c for c in coverage.columns if 'season' in c.lower()),None)
if comp_col and season_col:
    pats = ['premier league','la liga','serie a','bundesliga','ligue 1']
    for pat in pats:
        sub=coverage[coverage[comp_col].astype(str).str.lower().str.contains(pat,regex=False)]
        summary['five_league_coverage_rows'].extend(sub.to_dict('records'))
summary['integrity']={'match_id_unique':bool(matches['match_id'].is_unique) if 'match_id' in matches else None,'shot_xg_column_candidates':[c for c in shots.columns if 'xg' in c.lower()],'match_key_columns':[c for c in matches.columns if c.lower() in ('match_id','competition_id','season','date','kickoff','home_team','away_team')] }
(OUT/'openplay_audit_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=str))
print(json.dumps({'summary_file':str(OUT/'openplay_audit_summary.json'),'manifest':manifest,'coverage_rows':len(coverage),'matches':len(matches),'shots':len(shots),'team_match_stats':len(teams),'five_league_rows':len(summary['five_league_coverage_rows'])},ensure_ascii=False,indent=2))

# Retrieval uses the official openplay Python reader to avoid stale release asset URLs.
