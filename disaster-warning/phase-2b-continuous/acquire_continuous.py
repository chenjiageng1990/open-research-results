import pathlib,urllib.request,urllib.parse,hashlib,io,json
from concurrent.futures import ThreadPoolExecutor,as_completed
import numpy as np,pandas as pd
from scipy.signal import butter,sosfilt
from obspy import read,UTCDateTime
P=pathlib.Path('days'); P.mkdir(exist_ok=True)
cat=pd.read_csv('initial_catalog.csv'); cat=cat[cat.station=='ILL18'].copy()
cat['start']=pd.to_datetime(cat.start,utc=True); cat['stop']=pd.to_datetime(cat.stop,utc=True)
marked=set()
for row in cat.itertuples():
 marked.update(pd.date_range(row.start.floor('D'),row.stop.floor('D'),freq='D'))
background=set()
for day in sorted(marked):
 for dd in range(1,6):
  d=day-pd.Timedelta(days=dd)
  if d.year!=day.year or d in marked or d in background or d-pd.Timedelta(days=1) in marked: continue
  background.add(d);break
dates=sorted(marked|background)
pd.DataFrame([{'day':d.strftime('%Y-%m-%d'),'marked':int(d in marked),'year':d.year} for d in dates]).to_csv('planned_days.csv',index=False)
base='https://eida.ethz.ch/fdsnws/dataselect/1/query'; sos=butter(4,[1,20],btype='bandpass',fs=100,output='sos')
bins=[(1,3),(3,5),(5,10),(10,20),(20,40)]
fr=np.fft.rfftfreq(3000,0.01); win=np.hanning(3000); masks=[(fr>=lo)&(fr<hi) for lo,hi in bins]
denied=set()
def one(day):
 name=day.strftime('%Y-%m-%d'); js=P/(name+'.json'); npz=P/(name+'.npz')
 if js.exists():
  r=json.loads(js.read_text())
  if r.get('http')==403:denied.add(day.year)
  return r
 r={'day':name,'year':int(day.year),'marked':day in marked}
 try:
  if day.year in denied:raise ValueError('no request after access denied for year')
  # one request = 24 covered hours and 30min warmup; no alternate endpoint.
  start=day-pd.Timedelta(minutes=30); end=day+pd.Timedelta(days=1)
  url=base+'?'+urllib.parse.urlencode(dict(network='9S',station='ILL18',location='--',channel='EHZ',starttime=start.strftime('%Y-%m-%dT%H:%M:%S'),endtime=end.strftime('%Y-%m-%dT%H:%M:%S')))
  r['url']=url
  with urllib.request.urlopen(url,timeout=120) as resp:
   r['http']=resp.status;b=resp.read();r.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
  if not b:raise ValueError('empty')
  s=read(io.BytesIO(b));s.merge(method=0);s.trim(UTCDateTime(start.to_pydatetime()),UTCDateTime(end.to_pydatetime())-.01,nearest_sample=True,pad=False)
  # split gaps; work only with continuous valid spans, align each to block boundaries.
  rms=np.full(2940,np.nan); powr=np.full((2940,5),np.nan)
  for tr in s.split():
   if tr.stats.sampling_rate!=100:continue
   offset=round((tr.stats.starttime-UTCDateTime(start.to_pydatetime()))*100)
   # allow at most half sample alignment; no padding. next full 30s block.
   a=(-offset)%3000; x=np.asarray(tr.data,dtype=float)
   if not np.isfinite(x).all(): continue
   y=sosfilt(sos,x-x[0]); n=(len(x)-a)//3000
   if n<=0:continue
   j0=(offset+a)//3000
   if j0<0 or j0+n>2940:continue
   filt=y[a:a+3000*n].reshape(-1,3000);rms[j0:j0+n]=np.sqrt(np.mean(filt**2,axis=1))
   if a<3000 and j0>0: rms[j0]=np.nan # exclude startup bin unless entire prehistory is present
   for i in range(0,n,200):
    j=min(i+200,n); z=x[a+i*3000:a+j*3000].reshape(-1,3000);z=(z-z.mean(axis=1)[:,None])*win
    ps=np.abs(np.fft.rfft(z,axis=1))**2; power=np.stack([ps[:,m].sum(axis=1) for m in masks],axis=1);powr[j0+i:j0+j]=power/np.maximum(power.sum(axis=1)[:,None],1e-12)
  ser=pd.Series(rms); ratio=(ser.rolling(2,min_periods=2).mean()/ser.shift(2).rolling(58,min_periods=58).median().clip(lower=1e-12)).to_numpy()
  feat=np.column_stack([np.log(np.maximum(ratio,1e-9)),np.log(np.maximum(powr,1e-9))])[60:]
  ok=np.isfinite(feat).all(axis=1)
  np.savez_compressed(npz,x=feat,valid=ok)
  r.update(status='ok',valid_bins=int(ok.sum()),total_bins=2880)
 except Exception as exc:
  r['status']='missing';r['reason']=type(exc).__name__+': '+str(exc)
  if getattr(exc,'code',None)==403:r['http']=403;denied.add(day.year)
 js.write_text(json.dumps(r));return r
if __name__=='__main__':
 print('planned days',len(dates),'marked',len(marked),'background',len(background),flush=True)
 # batches by year to avoid persistence on rejected datasets, 2 workers max.
 for y in sorted(set(d.year for d in dates)):
  dd=[d for d in dates if d.year==y]
  with ThreadPoolExecutor(max_workers=2) as pool:
   for result in pool.map(one,dd): print(result['day'],result['status'],result.get('valid_bins'),result.get('reason',''),flush=True)
