import json,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=json.loads(pathlib.Path('results/summary.json').read_text())['models'];a=json.loads(pathlib.Path('results/latency_audit.json').read_text())
names=['ratio','logistic','isolation']; labs=['Energy ratio','Spectral logistic','Isolation forest']; cols=['#567E9C','#D28C44','#A7A7A7']
fig,axs=plt.subplots(1,3,figsize=(11,4))
for i,n in enumerate(names):
 t=r[n]['test']; axs[0].bar(i,t['high_fresh'],color=cols[i]); axs[0].text(i,t['high_fresh']+.25,f"{t['high_fresh']}/{t['high_planned']}",ha='center')
 axs[1].bar(i,t['candidate_per_hour'],color=cols[i]); axs[1].text(i,t['candidate_per_hour']+.006,f"{t['candidate_per_hour']:.3f}",ha='center')
 axs[2].bar(i,a['deadline5'][n],color=cols[i]); axs[2].text(i,a['deadline5'][n]+.2,f"{a['deadline5'][n]}/{t['high_planned']}",ha='center')
axs[0].set(title='Any fresh detection',ylim=(0,12),ylabel='High-confidence segments')
axs[1].set(title='Unlabelled background',ylim=(0,.19),ylabel='Candidate declarations / h');axs[1].axhline(.05,c='#B84444',ls='--',label='Calibration budget');axs[1].legend(frameon=False,fontsize=8)
axs[2].set(title='Within 5 min of label onset',ylim=(0,12),ylabel='High-confidence segments')
for ax in axs:
 ax.set_xticks(range(3),labs,rotation=25,ha='right',fontsize=8);ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2)
fig.suptitle('Held-out 2021–2022: discrimination improves but prompt detection does not',fontsize=13)
fig.text(.5,.01,'11 high-confidence segments planned; 10 scoreable. Background is not independently confirmed negative.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.04,1,.94]); fig.savefig('results/phase2b.svg',bbox_inches='tight',metadata={'Date':None})
