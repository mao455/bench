"""Compare actual pre-fork observations, internal logs and issued actions, without resimulation."""
import numpy as np,h5py
from b2d.lab.core import read,lines,LAB
from .state import SP

def compare(a,b,fork=400):
    ca=read(SP/'cards'/f'{a}.json');cb=read(SP/'cards'/f'{b}.json');ra=LAB/'runs'/ca['run_id'];rb=LAB/'runs'/cb['run_id']
    arrays=[];obs=[]
    for c,r in [(ca,ra),(cb,rb)]:
        with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:arrays.append((f['robot/qpos'][:],f['action/commanded'][:]))
        obs.append([x for x in lines(r/'audit/decisions.jsonl') if x['command']=='get_action_chunk'])
    n=min(fork,len(arrays[0][0]),len(arrays[1][0]));dq=np.max(abs(arrays[0][0][:n]-arrays[1][0][:n]),axis=1);da=np.max(abs(arrays[0][1][:n]-arrays[1][1][:n]),axis=1)
    bad=np.flatnonzero(dq>.03);camera_diff=sum(x['cameras']!=y['cameras'] for x,y in zip(obs[0][:n],obs[1][:n]));internal=[]
    for run in [ra,rb]:
        e=lines(run/'policy.log') if False else []
        import json
        for s in (run/'policy.log').read_text(errors='replace').splitlines():
            try:r=json.loads(s)
            except ValueError:continue
            if r.get('skill_event') in ('transition','bridge_measured_arrival','prepare_ACT_handoff') and r['tick']<fork:e.append({k:r[k] for k in ('tick','skill_event','mode') if k in r}|{'next_mode':r.get('next_mode')})
        internal.append(e)
    return dict(A=a,B=b,layout=ca['episodes'][0],fork_tick=fork,prefix_frames=n,prefix_max_measured_rad=float(dq.max()),prefix_max_command_rad=float(da.max()),first_measured_difference_over003=int(bad[0]) if len(bad) else None,camera_frames_different=camera_diff,internal_transition_sequences_equal=internal[0]==internal[1],same_history_prefix=not len(bad) and camera_diff==0 and internal[0]==internal[1],causal_scope='shared prefix' if not len(bad) and camera_diff==0 and internal[0]==internal[1] else 'layout-level only; do not widen .03rad/2tick tolerances')
