"""Same logged legal state, same decoded RGB, original versus source acceptance.
No simulation or ACT inference. Original-RGB reconstruction errors are explicit.
"""
import contextlib,io,sys,os,subprocess,json
import cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines
from .state import SP,CANDIDATES,candidate_hash
from b2d.control import Obs,JointLayout

def sample(method,cid,ticks):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
 directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 from first_ball import Policy
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
 rec={r['tick']:r for r in lines(run/'audit/attempt27_layers.jsonl') if r['tick'] in ticks};out=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as h:
  for tick in ticks:
   row=rec[tick];state=row['legal_controller_state_before_observe']
   if state.get('downstream'):continue
   p=Policy(layout)
   for key,val in state.items():
    if key=='support_source':
     if hasattr(p,key):
      for k,v in val.items():setattr(p.support_source,k,np.asarray(v) if k=='plane' and v is not None else v)
    elif key=='box_history':setattr(p,key,[(a,np.asarray(b)) for a,b in val])
    elif key=='box_anchor_samples':setattr(p,key,[np.asarray(v) for v in val])
    else:setattr(p,key,np.asarray(val) if isinstance(val,list) else val)
   p.last_target=np.array(row['last_command']);p.initial_q=np.array(row['q']);events=[]
   p.event=lambda name,**kw:events.append(dict(event=name,**kw))
   obs=Obs(q=np.array(row['q']),rgb={k:cv2.cvtColor(cv2.imdecode(h[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in h['cameras']},instruction='')
   with contextlib.redirect_stdout(io.StringIO()):p.observe(obs);a=p.act(obs)[0]
   out.append(dict(tick=tick,mode_before=state['mode'],command=a.tolist(),logged_command=row['issued'],reconstruction_error_rad=float(np.max(abs(a-np.asarray(row['issued'])))),events=events,center_after=None if p.C is None else p.C.tolist(),goal_after=None if p.goal is None else p.goal.tolist()))
 result=dict(method=method,card=cid,candidate_hash=candidate_hash(directory),legal_inputs_only=True,ACT_calls=0,rows=out,scope='local first_ball.Policy restored from logged pre-observation state; same decoded JPEG RGB/q; fresh calls per tick, not a hypothetical continuous rollout; cannot assert bitwise identity to original RGB')
 write(SP/f'{cid}_{method}_logged_state_replay.json',result)
 return result

def compare(cid):
 from b2d.lab.reach27.geometry import events
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);changes=[e['tick'] for e in ev if e['skill_event']=='attempt27_supported_source' and e.get('changed')]
 ticks=sorted(set(changes[:6]+changes[-4:]+changes[::max(1,len(changes)//8)])) if changes else [80,100,120]
 methods=['distal_preshape_v8r','support_source_v1'];results=[]
 for method in methods:
  subprocess.run([sys.executable,'-m','b2d.lab.attempt27.source_state_replay','sample',method,cid,','.join(map(str,ticks))],cwd=PROJECT,check=True)
  results.append(read(SP/f'{cid}_{method}_logged_state_replay.json'))
 pairs=[]
 for a,b in zip(results[0]['rows'],results[1]['rows']):
  pairs.append(dict(tick=a['tick'],max_command_difference_rad=float(np.max(abs(np.array(a['command'])-b['command']))),parent_reconstruction_error_rad=a['reconstruction_error_rad'],candidate_reconstruction_error_rad=b['reconstruction_error_rad'],mode=a['mode_before'],source=[e for e in b['events'] if e['event']=='attempt27_supported_source']))
 result=dict(card=cid,legal_inputs_only=True,ACT_calls=0,ticks=ticks,rows=pairs,actual_offline_command_divergence=any(r['max_command_difference_rad']>1e-7 for r in pairs),scope='same-state local source decision; logged run follows candidate after its own fork; sampled earliest divergence only, not global first fork')
 write(SP/f'{cid}_source_command_attribution.json',result);print(cid,[(r['tick'],round(r['max_command_difference_rad'],7),round(r['candidate_reconstruction_error_rad'],7)) for r in pairs],flush=True)
if __name__=='__main__':
 if sys.argv[1]=='sample':sample(sys.argv[2],sys.argv[3],list(map(int,sys.argv[4].split(','))))
 else:compare(sys.argv[1])
