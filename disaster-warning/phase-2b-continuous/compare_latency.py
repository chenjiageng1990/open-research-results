import pathlib,json,pandas as pd
d=pd.read_csv('results/per_segment.csv')
h=d[(d.confidence=='high')&d.scoreable]
p=h.pivot(index='id',columns='method',values='delay_s')
a=p[['ratio','logistic']].dropna()
ret={'deadline5':(p<=300).sum().astype(int).to_dict(),'deadline10':(p<=600).sum().astype(int).to_dict(),'paired_hits':len(a),'logistic_slower_on_common':int((a.logistic>a.ratio).sum()),'median_paired_added_delay_s':float((a.logistic-a.ratio).median()) if len(a) else None}
pathlib.Path('results/latency_audit.json').write_text(json.dumps(ret,indent=2,allow_nan=False))
print(ret)
