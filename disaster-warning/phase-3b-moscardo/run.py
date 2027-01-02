import pandas as pd,numpy as np, pathlib,json,hashlib,math,sys
P=pathlib.Path(__file__).resolve().parent
p=P/'moscardo.tsv'
if not p.exists():
 import urllib.request
 with urllib.request.urlopen('https://doi.pangaea.de/10.1594/PANGAEA.919673?format=textfile',timeout=60) as r:p.write_bytes(r.read())
raw=p.read_bytes()
lines=raw.decode('utf-8').splitlines();n=next(i for i,l in enumerate(lines) if l.startswith('*/'))+1
d=pd.read_csv(p,sep='\t',skiprows=n);d.columns=['time','sec','up','mid','down','comment'];d['day']=d.time.str[:10]
def cross(x,dt,th):
 N=int(60/dt);w=math.ceil(5/dt)
 if len(x)<=N or not np.isfinite(x[:N]).all(): return None,None,None
 base=float(np.median(x[:N]));z=pd.Series(x).rolling(w,min_periods=w).median().to_numpy()-base; flag=(z>=th)&np.isfinite(z); flag[:N]=False
 hits=np.flatnonzero(flag & np.r_[False,flag[:-1]]&np.r_[False,False,flag[:-2]])
 return (int(hits[0]),float(z[hits[0]]),base) if len(hits) else (None,None,base)
def rows(th):
 a=[]
 for day,g in d.groupby('day',sort=True):
  year=int(day[:4])
  if year<2001:continue
  dt=2 if 2011<=year<=2012 else 1
  counts=g.groupby('time',sort=False).size(); mins=pd.to_datetime(counts.index)
  clock_ok=bool(len(counts)>=2 and np.all(np.diff(mins.asi8)==60*10**9) and (counts.iloc[1:-1]==60/dt).all() and 0<counts.iloc[0]<=60/dt and 0<counts.iloc[-1]<=60/dt)
  u=g.up.to_numpy();v=g.down.to_numpy()
  U,R,B=cross(u,dt,th) if clock_ok else (None,None,None)
  V,_,D=cross(v,dt,th) if clock_ok else (None,None,None)
  # Require observed contiguous data from 60s baseline to declaration; missing may hide first crossing.
  uok=U is not None and np.isfinite(u[:U+1]).all()
  vok=V is not None and np.isfinite(v[:V+1]).all()
  elig=bool(uok and vok)
  r=dict(day=day,split='development' if year<=2011 else 'test',dt_s=dt,rows=len(g),clock_ok=clock_ok,up_valid=int(np.isfinite(u).sum()),down_valid=int(np.isfinite(v).sum()),up_initial_median_cm=B,down_initial_median_cm=D,up_initial_range_cm=float(np.ptp(u[:60//dt])) if B is not None else None,down_initial_range_cm=float(np.ptp(v[:60//dt])) if D is not None else None,up_declaration_s=U*dt if U is not None else None,down_declaration_s=V*dt if V is not None else None,up_rise_cm=R,eligible=elig,lag_s=(V-U)*dt if elig else None,blackout_decl_s=None)
  if U is not None:
   x=u.copy();x[max(0,U-30//dt+1):U+1]=np.nan
   q,_,_=cross(x,dt,th);r['blackout_decl_s']=q*dt if q is not None else None
  a.append(r)
 return pd.DataFrame(a)
def evaluate(th):
 df=rows(th);dev=df[(df.split=='development')&df.eligible];pos=dev[dev.lag_s>0]
 fixed=max(0,float(dev.lag_s.median())) if len(dev) else None
 k=float(np.median(76/(pos.lag_s*np.sqrt(9.81*pos.up_rise_cm/100)))) if len(pos) else None
 df['fixed_prediction_lag_s']=np.where(df.up_declaration_s.notna(),fixed,np.nan) if fixed is not None else np.nan
 df['scaled_prediction_lag_s']=76/(k*np.sqrt(9.81*df.up_rise_cm/100)) if k else np.nan
 te=df[(df.split=='test')]; common=te[te.eligible & te.fixed_prediction_lag_s.notna() & te.scaled_prediction_lag_s.notna()]
 out=dict(threshold_cm=th,development_planned=int((df.split=='development').sum()),development_pairs=len(dev),development_positive_lags=len(pos),fixed_lag_s=fixed,k=k,test_planned=len(te),test_pairs=int(te.eligible.sum()),test_common=len(common),test_nonpositive_lags=int((te.lag_s<=0).sum()),positive_budget_counts={str(i):int((te.lag_s>i).sum()) for i in [0,15,30,60,120,600]},scores={},blackout_nominal_up_triggers=int(te.up_declaration_s.notna().sum()),blackout_new_up_triggers=int(te.blackout_decl_s.notna().sum()),blackout_positive_budget_count=int(((te.down_declaration_s-te.blackout_decl_s)>0).where(te.eligible,False).sum()),upstream_absent_predictions=0)
 for label in ['fixed','scaled']:
  e=common[label+'_prediction_lag_s']-common.lag_s
  out['scores'][label]=dict(mae_s=float(e.abs().mean()) if len(e) else None,mean_signed_error_s=float(e.mean()) if len(e) else None,late_count=int((e>0).sum()))
 return df,out
allr=[]
for th in [50,20,80]:
 df,res=evaluate(th);df.to_csv(P/f'events_{th}cm.csv',index=False);allr.append(res)
summary=dict(source_sha256=hashlib.sha256(raw).hexdigest(),source_bytes=len(raw),rows=len(d),archived_dates=d.day.nunique(),results=allr,versions={'python':sys.version.split()[0],'pandas':pd.__version__,'numpy':np.__version__})
(P/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n');print(json.dumps(summary,indent=2,allow_nan=False))
