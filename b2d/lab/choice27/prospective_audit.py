"""Recompute pre-action reference witnesses from cutoff legal histories only."""
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,events
from .reference_watch import ReferenceWatch
from .state import SP

def replay(cid,poison_future_after=None):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];G=Geometry()
 obs={r['query']-1:r for r in lines(run/'audit/decisions.jsonl') if r['command']=='get_action_chunk'}
 # The preceding command event holds the prior stored goal/phase. No object/score keys are opened.
 ev=events(run,ep);commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'}
 import h5py
 path=next((run/'recordings').rglob('*.hdf5'))
 with h5py.File(path) as f:a=f['action/commanded'][:]
 actual=lines(run/'audit/choice27_reference_predictions.jsonl');watch=ReferenceWatch();rows=[]
 for saved in actual:
  tick=saved['input_cutoff_tick']
  if poison_future_after is not None and tick>poison_future_after:break
  before=commands.get(tick-1)
  if before is None:continue
  q=obs[tick]['q'];P=G.poses(dict(zip(names,q)))['right_palm_link'];T=G.poses(dict(zip(names,map(float,a[tick-1]))))['right_palm_link']
  got=watch.update(tick,P[:3,3],T[:3,3],before['goal_m'],before['phase'])
  fields=['eligible','phase','history_frames','progress5_mm','goal_drift_mm','remaining_mm','issued_tracking_mm']
  differences={}
  for key in fields:
   x,y=got[key],saved[key]
   equal=x==y if isinstance(x,(bool,str,int)) or x is None or y is None else abs(x-y)<1e-4
   if not equal:differences[key]=[x,y]
  rows.append(dict(tick=tick,matches=not differences,differences=differences,prediction=got))
 return rows

def main(cid):
 rows=replay(cid);trigger=next((r['tick'] for r in rows if r['prediction']['eligible']),None);cutoff=trigger if trigger is not None else rows[-1]['tick'] if rows else 400
 truncated=replay(cid,cutoff);prefix=[r for r in rows if r['tick']<=cutoff]
 out=dict(card=cid,valid_replay_frames=len(rows),matching_frames=sum(r['matches'] for r in rows),first_trigger=trigger,cutoff_tick=cutoff,cutoff_invariance=prefix==truncated,
          future_scores_read=False,rows=rows,scope='original legal q/issued command and stored pre-action goal; no extra policy call; predictions with mismatch are invalid')
 write(SP/f'{cid}_prospective_replay.json',out);print({k:v for k,v in out.items() if k!='rows'})
if __name__=='__main__':
 import sys
 main(sys.argv[1])
