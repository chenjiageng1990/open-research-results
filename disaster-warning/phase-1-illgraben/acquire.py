import pathlib, urllib.request, urllib.parse, zipfile, hashlib, io, json, csv, math
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd, numpy as np
from obspy import read, UTCDateTime
from scipy.signal import butter,sosfilt
BASE='https://eida.ethz.ch/fdsnws/dataselect/1/query'
EVENTS='https://www.envidat.ch/dataset/119e182c-01f5-44c2-96d7-4fba7133a844/resource/6a5bb9d8-f572-4571-a6b3-0858883c20f5/download/df_characteristics_illgraben_2019-2022.zip'
META='https://eida.ethz.ch/fdsnws/station/1/query?network=9S&station=ILL*&starttime=2019-01-01&endtime=2022-12-31&level=channel&format=text'
stations=['ILL12','ILL13','ILL18']
root=pathlib.Path('.'); out=root/'features'; out.mkdir(exist_ok=True)
def fetch(u):
 with urllib.request.urlopen(u,timeout=75) as r: return r.status,r.read()
if not root.joinpath('events.zip').exists(): root.joinpath('events.zip').write_bytes(fetch(EVENTS)[1])
if not root.joinpath('station_9s_2019_22.txt').exists(): root.joinpath('station_9s_2019_22.txt').write_bytes(fetch(META)[1])
with zipfile.ZipFile('events.zip') as z:
 e=pd.read_csv(z.open([x for x in z.namelist() if x.endswith('.csv')][0]),sep=';')
ts=(pd.to_datetime(e.iloc[:,0],format='%d.%m.%Y %H:%M',errors='coerce')-pd.Timedelta(hours=1)).dropna().tolist()
meta=pd.read_csv('station_9s_2019_22.txt',sep='|')
meta=meta[(meta.Station.isin(stations))&(meta.Channel=='EHZ')&(meta.SampleRate==100)].copy()
meta['s']=pd.to_datetime(meta.StartTime,format='mixed'); meta['e']=pd.to_datetime(meta.EndTime,format='mixed')
windows=[]
for i,t in enumerate(ts):
 control=None
 for dd in range(1,5):
  ct=t-pd.Timedelta(days=dd)
  if not any(abs((ct-x).total_seconds())<3*3600 for x in ts): control=ct;break
 for kind,tt in [('event',t),('control',control)]:
  for station in stations: windows.append((i,kind,t,tt,station))
sos=butter(4,[1,20],btype='bandpass',output='sos',fs=100)
def one(w):
 i,kind,t,tt,station=w
 fname=out/f'{i:02d}_{kind}_{station}.json'
 if fname.exists(): return json.loads(fname.read_text())
 record=dict(event_id=i+1,event_utc=str(t),kind=kind,reference_utc=str(tt),station=station,status='missing')
 try:
  if tt is None: raise ValueError('no candidate control')
  if tt.year>=2021 and station in ('ILL12','ILL13'): raise ValueError('not requested after repeated 403 in 2021 ILL12/ILL13; no access workaround')
  st=tt-pd.Timedelta(minutes=90)
  if not ((meta.Station==station)&(meta.s<=st)&(meta.e>=tt)).any(): raise ValueError('outside station inventory epoch')
  q=dict(network='9S',station=station,location='--',channel='EHZ',starttime=st.isoformat(),endtime=tt.isoformat())
  u=BASE+'?'+urllib.parse.urlencode(q); record['url']=u
  status,b=fetch(u); record.update(http=status,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
  if not b: raise ValueError('empty response')
  s=read(io.BytesIO(b)); s.merge(method=0)
  s.trim(UTCDateTime(st.to_pydatetime()),UTCDateTime(tt.to_pydatetime())-0.01,nearest_sample=True,pad=False)
  if len(s)!=1 or s[0].stats.sampling_rate!=100: raise ValueError('multiple traces or wrong rate')
  tr=s[0]; x=tr.data
  if np.ma.isMaskedArray(x) and np.any(np.ma.getmaskarray(x)):raise ValueError('trace gap')
  if len(x)!=540000 or abs(tr.stats.starttime-UTCDateTime(st.to_pydatetime()))>0.005:raise ValueError(f'incomplete window: {len(x)} samples')
  x=np.asarray(x,dtype=float)
  if not np.isfinite(x).all():raise ValueError('nonfinite data')
  # No global mean subtraction; first sample is a causal initial baseline.
  y=sosfilt(sos,x-x[0]); rms=np.sqrt(np.mean(y.reshape(-1,3000)**2,axis=1))
  record.update(status='ok',samples=len(x),rms=rms.tolist())
 except Exception as exc:record['reason']=type(exc).__name__+': '+str(exc)
 fname.write_text(json.dumps(record,ensure_ascii=False,allow_nan=False))
 return record
if __name__=='__main__':
 print('events',len(ts),'windows',len(windows),flush=True)
 with ThreadPoolExecutor(max_workers=4) as pool:
  fut=[pool.submit(one,w) for w in windows]
  for j,f in enumerate(as_completed(fut),1):
   r=f.result(); print(j,r['event_id'],r['kind'],r['station'],r['status'],r.get('reason',''),flush=True)
