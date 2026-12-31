import json, pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=json.loads(pathlib.Path('results/summary.json').read_text())
names=['full_single','full_fixed','full_weak_logistic','ILL18_available']
labels=['Best single','Fixed 2 of 3','Weak logistic','ILL18 extended']
s=[next(v for v in r['results'] if v['scenario']==n and v['delay_s']==0) for n in names]
fig,ax=plt.subplots(figsize=(8.8,4.8));x=range(len(s))
for i,v in enumerate(s):
 ax.bar(i-.18,100*v['hits']/v['n'],.35,color='#176B86');ax.bar(i+.18,100*v['control_alerts']/v['n'],.35,color='#C97C3B')
 ax.text(i-.18,100*v['hits']/v['n']+2,f"{v['hits']}/{v['n']}",ha='center',fontsize=10)
 ax.text(i+.18,100*v['control_alerts']/v['n']+2,f"{v['control_alerts']}/{v['n']}",ha='center',fontsize=10)
ax.set(xticks=list(x),xticklabels=labels,ylabel='Windows with a timely candidate trigger (%)',ylim=(0,105))
ax.axvline(2.5,ls=':',c='gray'); ax.grid(axis='y',alpha=.22); ax.spines[['top','right']].set_visible(False)
ax.bar([],[],color='#176B86',label='Event windows');ax.bar([],[],color='#C97C3B',label='Matched control windows');ax.legend(frameon=False,loc='upper left')
fig.suptitle('Illgraben phase 1: higher trigger rate is not necessarily better',fontsize=13)
fig.text(.5,.01,'Extended ILL18 uses a different, larger subset. Control triggers are not confirmed false alarms.',ha='center',fontsize=9);fig.tight_layout(rect=[0,.04,1,.94])
fig.savefig('results/phase1_comparison.svg',bbox_inches='tight',metadata={'Date':None})
