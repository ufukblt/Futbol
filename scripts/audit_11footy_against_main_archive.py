#!/usr/bin/env python3
"""Exact, non-fuzzy 11footy vs canonical workbook audit. No source rows modified."""
import argparse, sqlite3, re, unicodedata, json
from pathlib import Path
import pandas as pd

LEAGUE = {'Premier League':'england.premier-league','La Liga':'spain.la-liga','Bundesliga':'germany.bundesliga','Serie A':'italy.serie-a','Ligue 1':'france.ligue-1'}
ALIASES = {
'Ipswich':'Ipswich Town','Newcastle':'Newcastle United','Bournemouth':'AFC Bournemouth','Brighton':'Brighton & Hove Albion','Coventry':'Coventry City','Hull':'Hull City','Leeds':'Leeds United','Man City':'Manchester City','Man Utd':'Manchester United',"Nott'm Forest":'Nottingham Forest','Spurs':'Tottenham Hotspur',
'Atlético de Madrid':'Atlético Madrid','CA Osasuna':'Osasuna','Celta':'Celta Vigo','Celta de Vigo':'Celta Vigo','Deportivo A Coruña':'Deportivo','RC Deportivo':'Deportivo','Deportivo Alavés':'Alavés','Elche CF':'Elche','FC Barcelona':'Barcelona','Getafe CF':'Getafe','Levante UD':'Levante','Málaga CF':'Málaga','R. Racing Club':'Racing Santander','RCD Espanyol de Barcelona':'Espanyol','Sevilla FC':'Sevilla','Valencia CF':'Valencia','Villarreal CF':'Villarreal',
'1. FC Köln':'FC Cologne','1. FSV Mainz 05':'Mainz','Bayer 04 Leverkusen':'Bayer Leverkusen','Elversberg':'SV Elversberg','FC Bayern München':'Bayern Munich','FC Schalke 04':'Schalke 04','FC Union Berlin':'1. FC Union Berlin','Hamburger SV':'Hamburg SV','Paderborn':'SC Paderborn 07','SV 07 Elversberg':'SV Elversberg','SV Werder Bremen':'Werder Bremen',
'Milan':'AC Milan','Roma':'AS Roma',
'Angers SCO':'Angers','Auxerre':'AJ Auxerre','Estac Troyes':'Troyes','FC Lorient':'Lorient','Havre Athletic Club':'Le Havre AC','LOSC Lille':'Lille','Le Mans FC':'Le Mans','Monaco':'AS Monaco','OGC Nice':'Nice','Olympique Lyonnais':'Lyon','Olympique de Marseille':'Marseille','Paris Saint Germain':'Paris Saint-Germain','RC Lens':'Lens','RC Strasbourg Alsace':'Strasbourg','Stade Brestois 29':'Brest','Stade Rennais FC':'Stade Rennais','Toulouse FC':'Toulouse'}

def norm(value):
    s=unicodedata.normalize('NFKD',str(value)).encode('ascii','ignore').decode().lower().replace('&',' and ')
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',s).split())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--sqlite',required=True); ap.add_argument('--workbook',required=True); ap.add_argument('--out',required=True)
    a=ap.parse_args(); outdir=Path(a.out); outdir.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(a.sqlite)
    src=pd.read_sql_query('''select m.match_id,m.local_date,m.league_key,ht.name home,at.name away,m.home_goals,m.away_goals,
      hx.xg source_home_xg,ax.xg source_away_xg,hx.tracked_shots home_tracked_shots,ax.tracked_shots away_tracked_shots
      from matches m left join teams ht on ht.team_id=m.home_team_id left join teams at on at.team_id=m.away_team_id
      left join match_team_xg hx on hx.match_id=m.match_id and hx.team_id=m.home_team_id
      left join match_team_xg ax on ax.match_id=m.match_id and ax.team_id=m.away_team_id''',con)
    main=pd.read_excel(a.workbook,sheet_name='Mac_Duzeyi')
    src['date_key']=pd.to_datetime(src.local_date).dt.strftime('%Y-%m-%d'); main['date_key']=pd.to_datetime(main.Tarih).dt.strftime('%Y-%m-%d')
    src['home_key']=src.home.map(norm); src['away_key']=src.away.map(norm); main['league_key']=main.Lig.map(LEAGUE)
    main['home_key']=main['Ev Sahibi'].map(lambda x:norm(ALIASES.get(x,x))); main['away_key']=main.Deplasman.map(lambda x:norm(ALIASES.get(x,x)))
    src['key']=list(zip(src.league_key,src.date_key,src.home_key,src.away_key)); main['key']=list(zip(main.league_key,main.date_key,main.home_key,main.away_key))
    if src.key.duplicated().any() or main.key.duplicated().any(): raise SystemExit('FAIL: duplicate canonical keys')
    lookup={k:i for i,k in enumerate(src.key)}; rows=[]; misses=[]
    for idx,r in main.iterrows():
        j=lookup.get(r.key)
        if j is None: misses.append({'workbook_row':idx+2,'league':r.Lig,'date':r.date_key,'home':r['Ev Sahibi'],'away':r.Deplasman,'status':'UNMATCHED_EXACT_KEY'}); continue
        z=src.iloc[j]
        rows.append({'workbook_row':idx+2,'source_match_id':int(z.match_id),'league':r.Lig,'date':r.date_key,'home':r['Ev Sahibi'],'away':r.Deplasman,
        'main_home_goals':r['Ev Gol'],'main_away_goals':r['Dep Gol'],'source_home_goals':z.home_goals,'source_away_goals':z.away_goals,
        'main_home_xg':r['Ev xG'],'main_away_xg':r['Dep xG'],'source_home_xg':z.source_home_xg,'source_away_xg':z.source_away_xg,
        'home_tracked_shots':z.home_tracked_shots,'away_tracked_shots':z.away_tracked_shots})
    m=pd.DataFrame(rows); u=pd.DataFrame(misses,columns=['workbook_row','league','date','home','away','status'])
    m.to_csv(outdir/'11footy_main_archive_exact_matches.csv',index=False); u.to_csv(outdir/'11footy_main_archive_unmatched.csv',index=False)
    sums=[]
    for league,g in m.groupby('league'):
        both=g.main_home_xg.notna()&g.main_away_xg.notna()&g.source_home_xg.notna()&g.source_away_xg.notna()
        scores=g.main_home_goals.notna()&g.main_away_goals.notna()&g.source_home_goals.notna()&g.source_away_goals.notna()
        eq=(g.main_home_goals==g.source_home_goals)&(g.main_away_goals==g.source_away_goals)
        sums.append({'league':league,'matched':len(g),'both_xg':int(both.sum()),'scores_compared':int(scores.sum()),'scores_equal':int((scores&eq).sum()),
        'home_xg_mae':float((g.loc[both,'main_home_xg']-g.loc[both,'source_home_xg']).abs().mean()) if both.any() else None,
        'away_xg_mae':float((g.loc[both,'main_away_xg']-g.loc[both,'source_away_xg']).abs().mean()) if both.any() else None})
    pd.DataFrame(sums).to_csv(outdir/'11footy_main_archive_league_summary.csv',index=False)
    scoremask=m.main_home_goals.notna()&m.main_away_goals.notna()&m.source_home_goals.notna()&m.source_away_goals.notna()
    scoreeq=(m.main_home_goals==m.source_home_goals)&(m.main_away_goals==m.source_away_goals)
    print({'workbook_rows':len(main),'matched_exact':len(m),'unmatched_exact':len(u),'score_pairs_compared':int(scoremask.sum()),'score_pairs_equal':int((scoremask&scoreeq).sum()),'source_xg_pairs':int((m.source_home_xg.notna()&m.source_away_xg.notna()).sum()),'fuzzy_matching_used':False})
    if int((scoremask&~scoreeq).sum())>0: raise SystemExit('FAIL: score disagreements require review')
    q=pd.read_sql_query("""select x.match_id,x.team_id,x.xg team_xg,x.tracked_shots,coalesce(s.shot_count,0) shot_count,s.shot_xg
      from match_team_xg x left join (select match_id,team_id,count(*) shot_count,sum(xg) shot_xg from tracked_shots group by match_id,team_id) s
      on s.match_id=x.match_id and s.team_id=x.team_id""",con)
    err=(q.team_xg-q.shot_xg).abs()
    scalar=lambda sql:int(pd.read_sql_query(sql,con).iloc[0,0])
    checks={'shot_rows':scalar('select count(*) from tracked_shots'),'team_match_xg_rows':len(q),
      'tracked_shots_count_match_rows':int((q.tracked_shots==q.shot_count).sum()),'team_xg_sum_reconciled_rows':int((err<=1e-6).sum()),
      'max_abs_team_vs_shot_xg_sum_error':float(err.max()),
      'duplicate_shot_ids':scalar('select count(*) from (select shot_id from tracked_shots group by shot_id having count(*)>1)'),
      'duplicate_team_match_xg_keys':scalar('select count(*) from (select match_id,team_id from match_team_xg group by match_id,team_id having count(*)>1)'),
      'null_shot_xg':scalar('select count(*) from tracked_shots where xg is null'),
      'out_of_range_shot_xg':scalar('select count(*) from tracked_shots where xg<0 or xg>1'),
      'null_coordinates':scalar('select count(*) from tracked_shots where x_m is null or y_m is null'),
      'out_of_pitch_coordinates':scalar('select count(*) from tracked_shots where x_m<0 or x_m>105 or y_m<0 or y_m>68'),
      'orphan_match_links':scalar('select count(*) from tracked_shots s left join matches m using(match_id) where m.match_id is null'),
      'invalid_team_links':scalar('select count(*) from tracked_shots s left join matches m using(match_id) where s.team_id not in (m.home_team_id,m.away_team_id)'),
      'penalty_situation_mismatches':scalar("select count(*) from tracked_shots where (situation='penalty') != (is_penalty=1)")}
    (outdir/'11footy_shot_integrity.json').write_text(json.dumps(checks,indent=2)+'\\n')
    print({'shot_integrity':checks})
    if checks['tracked_shots_count_match_rows']!=checks['team_match_xg_rows'] or checks['team_xg_sum_reconciled_rows']!=checks['team_match_xg_rows'] or any(checks[k] for k in ['duplicate_shot_ids','duplicate_team_match_xg_keys','null_shot_xg','out_of_range_shot_xg','null_coordinates','out_of_pitch_coordinates','orphan_match_links','invalid_team_links','penalty_situation_mismatches']):
        raise SystemExit('FAIL: shot-level integrity checks failed')
if __name__=='__main__': main()
