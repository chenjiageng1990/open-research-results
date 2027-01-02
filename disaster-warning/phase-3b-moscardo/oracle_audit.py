"""Secondary diagnostic after primary calibration failure: annotation-conditioned, NOT automatic prediction."""
import pathlib,re,json,pandas as pd,numpy as np
P=pathlib.Path(__file__).resolve().parent
p=P/'moscardo.tsv';n=next(i for i,l in enumerate(p.read_text().splitlines()) if l.startswith('*/'))+1
d=pd.read_csv(p,sep='\t',skiprows=n);d.columns=['time','sec','up','mid','down','comment'];d['day']=d.time.str[:10]
primary=pd.read_csv(P/'events_50cm.csv')
a=[]
for day,g in d.groupby('day'):
 if int(day[:4])<2001:continue
 dt=2 if 2011<=int(day[:4])<=2012 else 1
 row=primary[primary.day==day].iloc[0];labels={'upstream':{},'downstream':{}}
 for i,txt in enumerate(g.comment.fillna('')):
  for m in re.finditer(r'(upstream|downstream) start(?: \((\d+)\))?',txt):
   labels[m[1]].setdefault(m[2] or '1',[]).append(i*dt)
 # First upstream annotated surge only; do not choose later surge because it matches.
 us=sorted((x[0],k) for k,x in labels['upstream'].items() if len(x)==1)
 u,k=us[0] if us else (None,None)
 vs=labels['downstream'].get(k,[]);v=vs[0] if len(vs)==1 else None
 matched=u is not None and v is not None and bool(row.clock_ok)
 a.append(dict(day=day,split=row.split,surge=k,up_label_s=u,down_label_s=v,matched=matched,annotation_lag_s=v-u if matched else None,threshold_lag_s=row.lag_s,threshold_up_s=row.up_declaration_s,threshold_down_s=row.down_declaration_s))
df=pd.DataFrame(a);dev=df[(df.split=='development')&df.matched];test=df[df.split=='test'];m=test[test.matched].copy();baseline=float(dev.annotation_lag_s.median())
df['oracle_fixed_forecast_lag_s']=np.where(df.matched,baseline,np.nan);df['oracle_fixed_error_s']=df.oracle_fixed_forecast_lag_s-df.annotation_lag_s
df.to_csv(P/'annotation_audit.csv',index=False)
e=baseline-m.annotation_lag_s
out=dict(development_planned=int((df.split=='development').sum()),development_match=len(dev),development_annotation_lags=dev.annotation_lag_s.tolist(),fixed_lag_s=baseline,test_planned=len(test),test_matched=len(m),test_annotation_lags=m.annotation_lag_s.tolist(),test_mae_s=float(e.abs().mean()),test_median_abs_error_s=float(e.abs().median()),test_late_predictions=int((e>0).sum()),test_early_predictions=int((e<0).sum()),test_positive_delay_budget={str(x):int((m.annotation_lag_s>x).sum()) for x in [0,15,30,60,120,600]},test_comparable_threshold_lag_abs_difference_s=(m.threshold_lag_s-m.annotation_lag_s).abs().tolist())
(P/'annotation_summary.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out,indent=2));print(df.to_string(index=False))
