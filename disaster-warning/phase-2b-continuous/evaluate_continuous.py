import json,pathlib,math
import numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
P=pathlib.Path('days'); O=pathlib.Path('results');O.mkdir(exist_ok=True)
cat=pd.read_csv('initial_catalog.csv');cat=cat[cat.station=='ILL18'].copy()
cat['start']=pd.to_datetime(cat.start,utc=True);cat['stop']=pd.to_datetime(cat.stop,utc=True)
cat=cat.sort_values('start').reset_index(drop=True)
planned=pd.read_csv('planned_days.csv'); met=[]; dates=[]; features=[]
for row in planned.itertuples():
 day=row.day; p=P/(day+'.json')
 if not p.exists():raise RuntimeError('still acquiring: '+day)
 m=json.loads(p.read_text());met.append(m)
 d=pd.Timestamp(day,tz='UTC')
 time=pd.date_range(d+pd.Timedelta(seconds=30),periods=2880,freq='30s')
 x=np.load(P/(day+'.npz'))['x'] if m['status']=='ok' else np.full((2880,6),np.nan)
 assert x.shape==(2880,6)
 dates.extend(time);features.extend(x)
pd.DataFrame(met).to_csv(O/'provenance.csv',index=False)
t=pd.DatetimeIndex(dates); X=np.array(features);valid=np.isfinite(X).all(axis=1)
secs=t.asi8//10**9; yrs=t.year.to_numpy()
h=np.zeros(len(t),bool);unknown=np.ones(len(t),bool);hard=np.zeros(len(t),bool)
for r in cat.itertuples():
 if r.confidence=='high':h|=((t-pd.Timedelta(seconds=30)>=r.start)&(t<=r.stop))
 unknown&=~((t>=r.start-pd.Timedelta(minutes=10))&(t<=r.stop+pd.Timedelta(minutes=10)))
 if r.confidence in ['earthquake','rockfall']:hard|=((t>=r.start-pd.Timedelta(minutes=2))&(t<=r.stop+pd.Timedelta(minutes=2)))
train=yrs<=2019;cal=yrs==2020;test=yrs>=2021
train_idx=train&valid&(h|unknown|hard);labels=h[train_idx].astype(int)
assert labels.min()==0 and labels.max()==1
logistic=make_pipeline(StandardScaler(),LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=0))
logistic.fit(X[train_idx],labels)
iso=make_pipeline(StandardScaler(),IsolationForest(n_estimators=150,max_samples=512,random_state=0,n_jobs=1))
bkg=X[train&valid&unknown]; rng=np.random.default_rng(20261231)
iso.fit(bkg[rng.choice(len(bkg),size=min(20000,len(bkg)),replace=False)])
scores={}
for method in ['ratio','logistic','isolation']:
 scores[method]=np.full(len(t),np.nan)
 if method=='ratio':scores[method][valid]=X[valid,0]
 elif method=='logistic':scores[method][valid]=logistic.predict_proba(X[valid])[:,1]
 else:scores[method][valid]=-iso.decision_function(X[valid])
adj=np.r_[False,np.diff(secs)==30]; prevvalid=np.r_[False,valid[:-1]]&adj
prev2valid=np.r_[False,False,valid[:-2]]&adj&np.r_[False,adj[:-1]]
# Events know only catalog and coverage, not algorithm.
def scoped(mask):
 y=sorted(set(yrs[mask].tolist()))
 sections=[]
 for i,r in cat.iterrows():
  if r['start'].year not in y:continue
  eventmask=(t-pd.Timedelta(seconds=30)>=r.start)&(t<=r.stop)
  if r.confidence in ['earthquake','rockfall']:eventmask=(t>=r.start-pd.Timedelta(minutes=2))&(t<=r.stop+pd.Timedelta(minutes=2))
  if r.confidence=='high':total=max(1,math.floor((r.stop-r.start).total_seconds()/30))
  else:total=max(1,int(eventmask.sum()))
  covered=int((eventmask&valid&mask).sum())
  start_coverage=np.any(valid&mask&(t>=r.start)&(t<=r.start+pd.Timedelta(minutes=1)))
  available=(covered>=max(2,math.ceil(.5*total))) and bool(start_coverage if r.confidence=='high' else True)
  sections.append((i,r,np.flatnonzero(eventmask&valid&mask),covered,total,available))
 return sections
calitems=scoped(cal);testitems=scoped(test); tritems=scoped(train)
def decl(score,thr):
 flag=(score>=thr)&valid if math.isfinite(thr) else np.zeros(len(t),bool)
 sustained=flag & np.r_[False,flag[:-1]] & adj
 prevs=np.r_[False,sustained[:-1]] & adj
 # require observed below-threshold two bins back before a new declaration; left-censored at restart excluded.
 starts=sustained & ~prevs & prev2valid
 return starts,sustained
def evaluate(score,thr,mask,items):
 starts,sustained=decl(score,thr)
 bg=valid&mask&unknown; hbg=bg.sum()/120
 bga=int((starts&bg).sum()); flags=int((starts&mask).sum()); out=[]
 for i,r,ix,covered,total,avail in items:
  j=ix[starts[ix]]; inside=ix[sustained[ix]]
  delay=(t[j[0]]-r.start).total_seconds() if len(j) else None
  out.append(dict(id=i+1,start=r.start.isoformat(),stop=r.stop.isoformat(),confidence=r.confidence,covered_bins=covered,total_bins=total,scoreable=bool(avail),fresh=bool(len(j)),delay_s=delay,ongoing=bool(len(inside) and not len(j))))
 high=[a for a in out if a['confidence']=='high']; yes=[a for a in high if a['scoreable'] and a['fresh']]
 delays=[a['delay_s'] for a in yes]
 hardrows=[a for a in out if a['confidence'] in ['earthquake','rockfall']]
 result=dict(high_planned=len(high),high_scoreable=sum(a['scoreable'] for a in high),high_fresh=len(yes),high_ongoing=sum(a['scoreable'] and a['ongoing'] for a in high),candidate_background_episodes=bga,background_hours=float(hbg),candidate_per_hour=float(bga/hbg) if hbg else None,total_declarations=flags,median_delay_s=float(np.median(delays)) if delays else None,hard_planned=len(hardrows),hard_scoreable=sum(a['scoreable'] for a in hardrows),hard_declarations=sum(a['scoreable'] and a['fresh'] for a in hardrows),observed_hours=float((valid&mask).sum()/120))
 return result,out
allres={}; comparisons=[]; per=[]
for name,score in scores.items():
 if name=='ratio':grid=np.log([1.5,2,3,4,5,6,8,10,12,16,24,32,48,64,96,128,256]).tolist()+[float('inf')]
 else:grid=sorted(set(np.quantile(score[cal&valid],np.r_[np.linspace(.5,.99,50),.995,.999,.9995,.9999,1]).tolist()+[float('inf')]))
 cands=[]
 for th in grid:
  r,_=evaluate(score,th,cal,calitems)
  if r['candidate_per_hour'] is not None and r['candidate_per_hour']<=.05:
   cands.append((r['high_fresh'],-(r['median_delay_s'] if r['median_delay_s'] is not None else 1e12),-r['candidate_per_hour'],th,r))
 _,_,_,th,c=max(cands,key=lambda a:a[:4]); z,o=evaluate(score,th,test,testitems)
 allres[name]=dict(threshold=float(th) if math.isfinite(th) else 'never',calibration=c,test=z)
 comparisons.append(dict(method=name,threshold=allres[name]['threshold'],**z))
 for a in o:per.append(dict(method=name,**a))
summary={'planned_days':len(planned),'received_days':sum(m['status']=='ok' for m in met),'complete_days':sum(m.get('valid_bins')==2880 for m in met),'total_observed_hours':float(valid.sum()/120),'train_window_labels':{'positive':int(labels.sum()),'negative':int(len(labels)-labels.sum())},'models':allres}
(O/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
pd.DataFrame(comparisons).to_csv(O/'comparison.csv',index=False);pd.DataFrame(per).to_csv(O/'per_segment.csv',index=False)
print(json.dumps(summary,indent=2))
