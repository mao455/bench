"""Static scientific timeline from offline diagnostic arrays."""
import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def plot(paths,out):
 fig,axs=plt.subplots(3,len(paths),figsize=(6*len(paths),9),squeeze=False,sharex='col')
 for j,path in enumerate(paths):
  p=Path(path);d=json.loads((p/'diagnostic.json').read_text());a=np.load(p/'trajectories.npz');n=len(a['q']);t=np.arange(n)/20
  for k,name in enumerate(['pingpong','golf','soccer','tennis']):axs[0,j].plot(t,(a['balls'][k,:,2]-a['balls'][k,0,2])*1000,label=name)
  axs[0,j].axhline(20,color='grey',ls=':');axs[0,j].set_ylabel('ball center height change (mm)');axs[0,j].set_title(str(d['episode'])+' '+d['run']);axs[0,j].legend()
  for k,side in enumerate(['left','right']):axs[1,j].plot(t,(a['palm'][:,k,2]-a['palm'][0,k,2])*1000,label=side)
  axs[1,j].set_ylabel('palm height change by FK (mm)');axs[1,j].legend()
  # All joints shown separately; this panel is not used to claim a grasp domain.
  axs[2,j].plot(t,a['actions'][:n]-a['q'],alpha=.4,lw=.5);axs[2,j].set_ylabel('current command minus pre-action q (rad)');axs[2,j].set_xlabel('policy time (s)')
  for ax in axs[:,j]:ax.grid(alpha=.2)
 fig.tight_layout();fig.savefig(out,dpi=140);plt.close(fig)
if __name__=='__main__':plot(sys.argv[2:],sys.argv[1])
