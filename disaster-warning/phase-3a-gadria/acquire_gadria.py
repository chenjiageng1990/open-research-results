"""Download only public OSF files; verify archived SHA-256, stop on access errors."""
import hashlib, pathlib, urllib.request
P=pathlib.Path(__file__).resolve().parent
files={
 'seismic_infrasound_GDR.mat':('https://osf.io/download/3rfq4/','14f30aebf2faa5c2f4b62789a99196d995232b164ad22c7d8294a0d02cbfb57e'),
 'Force_plate_data.mat':('https://osf.io/download/x3u4q/','82a74e5863127e1b48ace11287f78b18908ed56949d4a41ea42f528b077af5e3'),
 'Flow_depth.mat':('https://osf.io/download/2sn5c/','e9ac321350c83c78f011550df1827a2578d695b0db3cc289ce249fbf8b53c15a')}
for n,(url,sha) in files.items():
 p=P/n
 if not p.exists():
  tmp=p.with_suffix('.part')
  with urllib.request.urlopen(url,timeout=60) as r, tmp.open('wb') as f:
   while b:=r.read(1024*1024): f.write(b)
  if hashlib.sha256(tmp.read_bytes()).hexdigest()!=sha:raise ValueError('checksum mismatch: '+n)
  tmp.rename(p)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('checksum mismatch: '+n)
 print(n,p.stat().st_size,sha)
