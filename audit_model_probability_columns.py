#!/usr/bin/env python3
import argparse,hashlib,json,math
from collections import Counter
from datetime import date
from pathlib import Path
from openpyxl import load_workbook
LEAGUES=['Premier League','La Liga','Bundesliga','Serie A','Ligue 1']
def run(path):
 p=Path(path); wb=load_workbook(p,read_only=True,data_only=True)
 try:
  ws=wb['Mac_Duzeyi']; rows=ws.iter_rows(values_only=True); h=next(rows); ix={x:i for i,x in enumerate(h)}
  counts=Counter(); sources=Counter(); dup=Counter(); miss=Counter(); dates=[]; invalid=[]
  for n,r in enumerate(rows,2):
   if not r or all(v is None for v in r): continue
   lg=r[ix['Lig']]; counts[lg]+=1; sources[str(r[ix['Kaynak']])]+=1
   for c in ['Tarih','Ev Sahibi','Deplasman','Ev Gol','Dep Gol','Ev xG','Dep xG']:
    if r[ix[c]] is None: miss[(lg,c)]+=1
   for c in ['Ev Şut','Dep Şut','Ev İsabetli Şut','Dep İsabetli Şut']:
    if c in ix and r[ix[c]] is None: miss[(lg,c)]+=1
   try: dates.append(date.fromisoformat(str(r[ix['Tarih']])[:10]))
   except Exception: invalid.append({'row':n,'field':'Tarih','value':str(r[ix['Tarih']])})
   dup[(lg,str(r[ix['Tarih']]),str(r[ix['Ev Sahibi']]),str(r[ix['Deplasman']]))]+=1
  s=wb['Zaman_Duyarli_Tahminler']; it=s.iter_rows(values_only=True); sh=next(it); si={x:i for i,x in enumerate(sh)}
  pcols=['Standart 1','Standart X','Standart 2','120g 1','120g X','120g 2']; bad=[]; sums=[]
  for n,r in enumerate(it,2):
   vals=[r[si[c]] for c in pcols]; ok=all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=1 for v in vals)
   sums_ok=ok and abs(sum(vals[:3])-1)<=0.01 and abs(sum(vals[3:])-1)<=0.01
   if not sums_ok: bad.append({'row':n,'values':vals})
  control=None
  if 'Kontrol_Donemi_Olasiliklari' in wb.sheetnames:
   q=wb['Kontrol_Donemi_Olasiliklari']; qi=iter(q.iter_rows(values_only=True)); qh=next(qi); qx={x:i for i,x in enumerate(qh)}; control={'rows':0,'bad_rows':0}
   for r in qi:
    if not r or all(v is None for v in r): continue
    control['rows']+=1; vals=[r[qx[c]] for c in ['Ham Ev','Ham Beraberlik','Ham Dep','Kalibre Ev','Kalibre Beraberlik','Kalibre Dep']]
    if not all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=1 for v in vals) or abs(sum(vals[:3])-1)>0.01 or abs(sum(vals[3:])-1)>0.01: control['bad_rows']+=1
  return {'schema':'phase1-canonical-data-audit-v2','file':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'match_rows':sum(counts.values()),'league_counts':dict(counts),'source_counts':dict(sources),'date_min':min(dates).isoformat() if dates else None,'date_max':max(dates).isoformat() if dates else None,'duplicate_fixture_keys':sum(v>1 for v in dup.values()),'invalid_dates':invalid,'missing_fields_by_league':{f'{k[0]}|{k[1]}':v for k,v in miss.items()},'time_weighted_prediction_rows':sum(1 for _ in range(s.max_row-1)),'time_weighted_probability_bad_rows':len(bad),'time_weighted_probability_examples':bad[:10],'control_probability_audit':control,'limitations':['Read-only structural audit; does not establish upstream data truth or license rights.','Does not alter the canonical workbook.']}
 finally: wb.close()
if __name__=='__main__':
 a=argparse.ArgumentParser(); a.add_argument('--workbook',required=True); a.add_argument('--out',default='phase1_canonical_data_audit.json'); z=a.parse_args(); out=run(z.workbook); Path(z.out).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({k:out[k] for k in ['match_rows','league_counts','duplicate_fixture_keys','time_weighted_probability_bad_rows','control_probability_audit']},ensure_ascii=False))