import itertools, json, math, pathlib, statistics
import numpy as np,pandas as pd
from collections import Counter
S=['ILL12','ILL13','ILL18']; TH=[1.5,2,3,4,5,6,8,10,12,16,24,32,48,64,96,128,256,float('inf')]
root=pathlib.Path('.'); result=root/'results'; result.mkdir(exist_ok=True)
files=list((root/'features').glob('*.json'))
assert len(files)==210, f"expected 210 feature files; got {len(files)}"
rows=[json.loads(p.read_text()) for p in files]; store={(r['event_id'],r['kind'],r['station']):r for r in rows}
assert len(store)==210
ids=sorted({r['event_id'] for r in rows})
ref={i:pd.Timestamp(store[i,'event',S[0]]['event_utc']) for i in ids}
audit=[]
def valid(i,k,s): return store[i,k,s]['status']=='ok'
def score(r):
 a=np.asarray(r['rms'],float); assert len(a)==180
 q=np.zeros(len(a))
 for j in range(59,len(a)):
  base=np.median(a[j-59:j-1]); q[j]=np.mean(a[j-1:j+1])/max(base,1e-12) if base>0 else 0
 return q
q={key:score(r) for key,r in store.items() if r['status']=='ok'}
for i in ids:
 d={'event_id':i,'year':ref[i].year,'event_utc':str(ref[i]),'event_stations':sum(valid(i,'event',s) for s in S),'control_stations':sum(valid(i,'control',s) for s in S),'complete_pair':all(valid(i,k,s) for s in S for k in ['event','control'])}
 d['missing_reasons']='; '.join(f"{k}/{s}: {store[i,k,s].get('reason','')}" for k in ['event','control'] for s in S if not valid(i,k,s));audit.append(d)
pd.DataFrame(audit).to_csv(result/'coverage.csv',index=False)
complete=[d['event_id'] for d in audit if d['complete_pair']]
dev=[i for i in complete if ref[i].year==2019]; test=[i for i in complete if ref[i].year>=2020]
assert dev and test, (dev,test)
def stationflags(i,k,s,t):
 a=q[i,k,s]
 flags=(a>=t) if math.isfinite(t) else np.zeros(len(a),bool)
 return flags & np.r_[False,flags[:-1]]
# j=59 ends at t_ref -60 min; require score at least j60 so prior warmup only. j=177 ends at -1 min, no alarm at or later.
def lead(i,k,active,rule,t,delay=0):
 if not active:return None
 vals=np.array([stationflags(i,k,s,t) for s in active])
 need=1 if rule=='single' else (2 if rule=='fixed' else min(2,len(active)))
 idx=np.flatnonzero(vals.sum(axis=0)>=need)
 idx=idx[(idx>=59)&(idx<=177)]
 if not len(idx): return None
 l=(179-int(idx[0]))*30-delay
 return l if l>=60 else None
def collect(group,active,rule,t,delay=0):
 a=[lead(i,'event',active,rule,t,delay) for i in group]
 b=[lead(i,'control',active,rule,t,0) for i in group]
 return a,b
def agg(a,b):
 vals=[v for v in a if v is not None]
 return dict(n=len(a),hits=len(vals),control_alerts=sum(v is not None for v in b),median_lead_min=statistics.median(vals)/60 if vals else None,hit10=sum(v>=600 for v in vals),q10_lead_min=float(np.quantile(vals,.1)/60) if vals else None)
def tune(active,rule,group=None):
 if group is None: group=dev
 candidates=[]
 for t in TH:
  a,b=collect(group,active,rule,t)
  p=agg(a,b)
  if p['control_alerts']<=math.floor(0.2*len(group)):
   candidates.append((p['hits'],p['median_lead_min'] if p['median_lead_min'] is not None else -1,-p['control_alerts'],t,p))
 return max(candidates,key=lambda x:x[:4])
singles=[(tune([s],'single'),s) for s in S]
best,single=max(singles,key=lambda x:x[0][:4]); fixed=tune(S,'fixed')
t1,t2=best[3],fixed[3]
def fmt(t):return t if math.isfinite(t) else 'never'
summary={'planned':len(ids),'dev_planned':sum(ref[i].year==2019 for i in ids),'test_planned':sum(ref[i].year>=2020 for i in ids),'dev':len(dev),'test':len(test),'stations':S,'best_single':single,'single_threshold':fmt(t1),'fixed_threshold':fmt(t2),'dev_single':best[4],'dev_fixed':fixed[4],'all_window_status':dict(Counter(r['status'] for r in rows)),'missing_reasons':dict(Counter(r.get('reason','') for r in rows if r['status']!='ok')),'results':[]}
details=[]
def scenario(name,rule,t,active,delay=0):
 a,b=collect(test,active,rule,t,delay)
 o={'scenario':name,'rule':rule,'active':'+'.join(active),'delay_s':delay,'threshold':fmt(t),**agg(a,b)}
 summary['results'].append(o)
 for i,x,y in zip(test,a,b):details.append({'scenario':name,'rule':rule,'event_id':i,'year':ref[i].year,'event_lead_s':x,'control_candidate_alert':int(y is not None)})
scenario('full_single','single',t1,[single])
scenario('full_fixed','fixed',t2,S)
scenario('full_adaptive','adaptive',t2,S)
for k in [2,1]:
 for active_tuple in itertools.combinations(S,k):
  active=list(active_tuple); name='remain_'+'_'.join(active)
  for rule in ['fixed','adaptive']: scenario(name,rule,t2,active)
  scenario(name,'single',t1,[single] if single in active else [])
for d in [30,60,120]:scenario('full_delay_'+str(d),'fixed',t2,S,d)
# Exploratory weak-window classifier, frozen before scoring; training data are only dev.
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
def xmat(i,k):
 return np.log(np.maximum(1e-9,np.stack([q[i,k,s] for s in S],axis=1)))[59:178]
X=np.vstack([xmat(i,k) for i in dev for k in ['event','control']])
Y=np.concatenate([np.full(119,int(k=='event')) for i in dev for k in ['event','control']])
model=make_pipeline(StandardScaler(),LogisticRegression(C=1.0,max_iter=1000,random_state=0))
model.fit(X,Y)
probs={(i,k): model.predict_proba(xmat(i,k))[:,1] for i in dev+test for k in ['event','control']}
def learnedlead(i,k,t):
 a=probs[i,k]>=t; idx=np.flatnonzero(a & np.r_[False,a[:-1]])
 return int((120-int(idx[0]))*30) if len(idx) else None
def lcollect(group,t):
 return ([learnedlead(i,'event',t) for i in group],[learnedlead(i,'control',t) for i in group])
choices=[]
for t in [0.5,0.55,0.60,0.65,0.70,0.75,0.80,0.85,0.90,0.95,0.99,float('inf')]:
 a,b=lcollect(dev,t); p=agg(a,b)
 if p['control_alerts']<=math.floor(.2*len(dev)): choices.append((p['hits'],p['median_lead_min'] if p['median_lead_min'] is not None else -1,-p['control_alerts'],t,p))
_,_,_,tl,pl=max(choices,key=lambda x:x[:4]); a,b=lcollect(test,tl)
summary['dev_logistic']=pl
summary['results'].append({'scenario':'full_weak_logistic','rule':'logistic','active':'+'.join(S),'delay_s':0,'threshold':fmt(tl),**agg(a,b)})
for i,x,y in zip(test,a,b):details.append({'scenario':'full_weak_logistic','rule':'logistic','event_id':i,'year':ref[i].year,'event_lead_s':x,'control_candidate_alert':int(y is not None)})
# Independently available ILL18 test, not numerically comparable to full-network subset.
d18=[i for i in ids if ref[i].year==2019 and all(valid(i,k,'ILL18') for k in ['event','control'])]
t18=[i for i in ids if ref[i].year>=2020 and all(valid(i,k,'ILL18') for k in ['event','control'])]
if d18 and t18:
 opt18=tune(['ILL18'],'single',d18); thr18=opt18[3]
 summary['ILL18_dev_n']=len(d18);summary['ILL18_test_n']=len(t18);summary['ILL18_dev']=opt18[4]
 for delay in [0,30,60,120]:
  a,b=collect(t18,['ILL18'],'single',thr18,delay)
  summary['results'].append({'scenario':'ILL18_available','rule':'single','active':'ILL18','delay_s':delay,'threshold':fmt(thr18),**agg(a,b)})
  for i,x,y in zip(t18,a,b):details.append({'scenario':'ILL18_available_delay_'+str(delay),'rule':'single','event_id':i,'year':ref[i].year,'event_lead_s':x,'control_candidate_alert':int(y is not None)})
pd.DataFrame(details).to_csv(result/'per_case.csv',index=False)
pd.DataFrame(summary['results']).to_csv(result/'comparison.csv',index=False)
(result/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False))
# Public provenance: only checksums, source URLs, status and derived result metrics, no raw data.
pd.DataFrame([{k:v for k,v in r.items() if k!='rms'} for r in rows]).sort_values(['event_id','kind','station']).to_csv(result/'provenance.csv',index=False)
print(json.dumps(summary,indent=2,ensure_ascii=False))
