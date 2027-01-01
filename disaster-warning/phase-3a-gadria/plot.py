import pathlib,json,matplotlib.pyplot as plt
p=pathlib.Path(__file__).resolve().parent
r=json.loads((p/'summary.json').read_text())
plt.rcParams['svg.fonttype']='none'
fig,axs=plt.subplots(1,2,figsize=(10,4))
m=r['relative_replay']
a=axs[0]
a.barh(['Ground vibration ratio','Frozen spectral model','Vibration AND acoustic','Vibration OR acoustic'],[m[k]['sustained_minutes'] for k in ['HHZ_ratio','HHZ_logistic','seismic_AND_any_acoustic','seismic_OR_any_acoustic']],color=['#4477aa','#cc6677','#999999','#228833'])
a.set_xlim(0,r['usable_relative_minutes']);a.set_xlabel('Sustained candidate state (min)');a.set_title('Relative replay; no absolute clock');a.invert_yaxis()
a=axs[1];lead=r['hydraulic']['nominal_lead_s'];a.bar(['MS1','MS2','MS3'],lead,color='#4477aa');a.axhline(60,color='#cc6677',ls='--',label='60 s simulated added delay');a.set_ylim(0,135);a.set_ylabel('Gauge crossing lag (s)');a.set_title('Three surges, one event');a.legend(loc='upper left',fontsize=8)
for i,v in enumerate(lead):a.text(i,v+3,f'{v:.0f}',ha='center')
fig.suptitle('Gadria, 2023-07-12: exploratory diagnostics, not a warning system');fig.tight_layout();fig.savefig(p/'results.svg',metadata={'Date':'2027-01-01'})
