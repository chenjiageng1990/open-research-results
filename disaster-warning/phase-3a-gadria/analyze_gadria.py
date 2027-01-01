"""Exploratory external-site replay. No operational warnings; waveform absolute times invalid."""
from pathlib import Path
import hashlib,json
import numpy as np, pandas as pd
from scipy.io import loadmat
from scipy.signal import butter,sosfilt
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

HERE=Path(__file__).resolve().parent
P=HERE.parent/'phase-2b-continuous'
if not P.exists(): P=HERE.parent/'disaster_phase2'
# The phase 2B development inputs must be built from the original acquisition script.
# Only the historical 2018-19 training rows are read. Frozen thresholds from phase 2B.
cat=pd.read_csv(P/'initial_catalog.csv');cat=cat[cat.station=='ILL18'].copy()
cat['start']=pd.to_datetime(cat.start,utc=True);cat['stop']=pd.to_datetime(cat.stop,utc=True)
days=pd.read_csv(P/'planned_days.csv'); xs=[]; ts=[]
for row in days.itertuples():
 if row.year>2019:continue
 p=P/'days'/(row.day+'.npz')
 if not p.exists():continue
 xs.append(np.load(p)['x']);ts.extend(pd.date_range(pd.Timestamp(row.day,tz='UTC')+pd.Timedelta(seconds=30),periods=2880,freq='30s'))
X=np.concatenate(xs);t=pd.DatetimeIndex(ts);valid=np.isfinite(X).all(axis=1)
high=np.zeros(len(t),bool);unknown=np.ones(len(t),bool);hard=np.zeros(len(t),bool)
for r in cat.itertuples():
 if r.confidence=='high':high|=((t-pd.Timedelta(seconds=30)>=r.start)&(t<=r.stop))
 unknown&=~((t>=r.start-pd.Timedelta(minutes=10))&(t<=r.stop+pd.Timedelta(minutes=10)))
 if r.confidence in ['earthquake','rockfall']:hard|=((t>=r.start-pd.Timedelta(minutes=2))&(t<=r.stop+pd.Timedelta(minutes=2)))
idx=valid&(high|unknown|hard)
assert int(high[idx].sum())==1068 and int((~high[idx]).sum())==61328
model=make_pipeline(StandardScaler(),LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=0)).fit(X[idx],high[idx].astype(int))
thresholds={'ratio':2.4849066497880004,'logistic':0.9995184349375928}

def features(x):
 y=sosfilt(butter(4,[1,20],btype='bandpass',fs=100,output='sos'),x-x[0])
 n=len(x)//3000;x=x[:n*3000].reshape(-1,3000)
 rms=np.sqrt((y[:n*3000].reshape(-1,3000)**2).mean(axis=1))
 ser=pd.Series(rms);ratio=(ser.rolling(2).mean()/ser.shift(2).rolling(58).median().clip(lower=1e-12)).to_numpy()
 f=np.fft.rfftfreq(3000,.01);z=(x-x.mean(axis=1)[:,None])*np.hanning(3000)
 ps=np.abs(np.fft.rfft(z,axis=1))**2
 p=np.stack([ps[:,(f>=lo)&(f<hi)].sum(axis=1) for lo,hi in [(1,3),(3,5),(5,10),(10,20),(20,40)]],axis=1)
 p=p/np.maximum(p.sum(axis=1)[:,None],1e-12)
 return np.column_stack([np.log(np.maximum(ratio,1e-9)),np.log(np.maximum(p,1e-9))])
def flags(score,threshold):
 v=np.isfinite(score);f=v&(score>=threshold);s=f&np.r_[False,f[:-1]]
 starts=s&~np.r_[False,s[:-1]]&np.r_[False,False,v[:-2]]
 return s, starts
def describe(s,a):
 return {'fresh_declarations_relative_min':[(int(j)+1)/2 for j in np.flatnonzero(a)],'sustained_minutes':float(s.sum()/2)}
S=loadmat(HERE/'seismic_infrasound_GDR.mat',squeeze_me=True);W=np.vstack([S['HHZ'],S['M']])
assert W.shape==(5,1080000) and np.isfinite(W).all()
assert len(S['T'])==8640000
res={'waveform_samples_per_channel':W.shape[1],'clock_samples':len(S['T']),'waveform_record_hours':W.shape[1]/100/3600,'clock_record_hours':len(S['T'])/100/3600,'absolute_clock_valid':False,'phase2_training_positive':int(high[idx].sum()),'phase2_training_negative_or_unknown':int((~high[idx]).sum()),'original_thresholds':thresholds}
rows={};sus=[]
# Infra threshold is a hypothetical cross-modal reuse of the frozen ratio, not calibrated for pressure.
for k,x in zip(['HHZ','M1','M2','M3','M4'],W):
 f=features(x);s,a=flags(f[:,0],thresholds['ratio']);rows[k+'_ratio']=describe(s,a);sus.append(s)
 if k=='HHZ':
  pr=np.full(len(f),np.nan);v=np.isfinite(f).all(axis=1);pr[v]=model.predict_proba(f[v])[:,1]
  s2,a2=flags(pr,thresholds['logistic']);rows[k+'_logistic']=describe(s2,a2)
  # diagnostic: only relative overlap; no reference-time scoring
  res['usable_relative_minutes']=float(v.sum()/2)
ss=np.stack(sus)
for name,s in [('seismic_AND_any_acoustic',ss[0]&ss[1:].any(axis=0)),('seismic_AND_two_acoustic',ss[0]&(ss[1:].sum(axis=0)>=2)),('seismic_OR_any_acoustic',ss.any(axis=0))]:
 a=s&~np.r_[False,s[:-1]];rows[name]=describe(s,a)
res['relative_replay']=rows
# Separate hydraulic subexperiment. Both gauge clocks are explicitly present, NOT reconstructed from seismic peaks.
H=loadmat(HERE/'Flow_depth.mat',squeeze_me=True)
sec=np.rint((H['tF']-H['tF'][0])*86400).astype(int)
keep=np.r_[True,np.diff(sec)>0]; duplicate_samples=int((~keep).sum());sec=sec[keep]
assert np.array_equal(sec,np.arange(4200))
# Three camera references from Belli et al. 2026 Table 1 (same event, not independent events).
cam=[1650,2130,2790] # 22:47:30, 22:55:30, 23:06:30 vs 22:20 UTC
# Pair crossings in a symmetric 3-minute interval around each published camera marker.
# Offline association ONLY; neither camera nor future FD2 is used to produce upstream crossing.
# Use first fresh crossing in each interval (possibly absent). Sensitivity grid declared as exploratory.
out=[]
for w in [5,15,30]:
 for delta in [10,20,30]:
  hits={}
  for key in ['FD3','FD2']:
   x=H[key][keep]; med=pd.Series(x).rolling(w,min_periods=w).median().to_numpy()
   base=float(np.median(x[:600])); flag=med>=base+delta
   hits[key]=sec[flag&~np.r_[False,flag[:-1]] & (sec>=600)]
  for i,c in enumerate(cam,1):
   rr={'smooth_s':w,'rise_cm':delta,'surge':i}
   for key in hits:
    z=hits[key][abs(hits[key]-c)<=180];rr[key+'_cross_s']=int(z[0]) if len(z) else None
   a,b=rr['FD3_cross_s'],rr['FD2_cross_s']
   rr['lead_s']=b-a if a is not None and b is not None else None
   out.append(rr)
df=pd.DataFrame(out);df.to_csv(HERE/'hydraulic_sensitivity.csv',index=False)
nom=df[(df.smooth_s==15)&(df.rise_cm==20)]
lead=nom.lead_s.to_list()
res['hydraulic']={'independent_depth_gauge_samples_each':len(sec),'duplicate_timestamp_samples_removed':duplicate_samples,'nominal_lead_s':lead,'sensitivity_valid_pairs':int(df.lead_s.notna().sum()),'sensitivity_total_pairs':len(df),'positive_lead_pairs':int((df.lead_s>0).sum()),'sensitivity_lead_range_s':[float(df.lead_s.min()),float(df.lead_s.max())],'net_positive_count_after_extra_delay_s':{str(d):int((nom.lead_s>d).sum()) for d in [0,15,30,60,120,600]}}
# Prior-surge travel-time forecast: only previous paired crossing; illustrative three surges, no cross-event validation.
res['hydraulic']['previous_surge_prediction_abs_error_s']=[abs(lead[i]-lead[i-1]) for i in [1,2]]
res['source_sha256']={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ['seismic_infrasound_GDR.mat','Force_plate_data.mat','Flow_depth.mat']}
(HERE/'summary.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n')
print(json.dumps(res,indent=2))
