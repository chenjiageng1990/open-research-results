import pathlib,pandas as pd,matplotlib.pyplot as plt,numpy as np
p=pathlib.Path(__file__).resolve().parent
d=pd.read_csv(p/'annotation_audit.csv');d=d[(d.split=='test') & d.threshold_lag_s.notna()]
x=np.arange(len(d));fig,ax=plt.subplots(figsize=(10,4));ax.bar(x-.18,d.threshold_lag_s,.36,label='First threshold declarations',color='#cc6677')
a=d.annotation_lag_s.to_numpy();ax.bar(x+.18,np.nan_to_num(a),.36,label='Matched source annotations',color='#4477aa')
for i,z in enumerate(a):
 if np.isnan(z):ax.text(i+.18,12,'N/A',fontsize=8,ha='center')
ax.axhline(600,ls='--',color='gray',label='10 min')
ax.set_xticks(x,d.day,rotation=30,ha='right');ax.set_ylabel('Local time difference (s)');ax.set_title('Threshold pairing can identify different surges');ax.legend(fontsize=8);fig.tight_layout();plt.rcParams['svg.fonttype']='none';fig.savefig(p/'results.svg',metadata={'Date':'2027-01-02'})
