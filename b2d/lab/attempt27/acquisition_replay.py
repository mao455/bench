"""Same-input real first-ball Policy replay, stop at first changed command."""
import os,sys,importlib.util,contextlib,io
import numpy as np,cv2,h5py
from b2d.control import Obs,JointLayout
from b2d.lab.core import PROJECT,read,write,LAB,lines
from .state import SP,CANDIDATES,candidate_hash

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main(cid,cap=200):
 cap=int(cap);parent=CANDIDATES/'support_source_v1';child=CANDIDATES/'acquisition_recovery_v1';sys.path.insert(0,str(parent));os.chdir(PROJECT/'data/Bench2Dex');c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'))
 a=module('parent_first_ball',parent/'first_ball.py').Policy(layout);b=module('child_first_ball',child/'first_ball.py').Policy(layout);rows=[];events=[]
 a.event=lambda *args,**kw:None;b.event=lambda name,**kw:events.append(dict(tick=b.t-1,event=name,**kw))
 layer={z['tick']:z for z in lines(r/'audit/attempt27_layers.jsonl')};starts=[t for t,z in layer.items() if z['legal_controller_state_before_observe'].get('mode')=='observe' and z['legal_controller_state_before_observe'].get('C') is not None and z['legal_controller_state_before_observe'].get('last_visible') is not None and t+1-z['legal_controller_state_before_observe']['last_visible']>10];start=min(starts) if starts else 0
 if start:
  state=layer[start]['legal_controller_state_before_observe']
  for p in [a,b]:
   for key,val in state.items():
    if key=='support_source':
     if hasattr(p,key):
      for k,v in val.items():setattr(p.support_source,k,np.asarray(v) if k=='plane' and v is not None else v)
    elif key=='box_history':setattr(p,key,[(u,np.asarray(v)) for u,v in val])
    elif key=='box_anchor_samples':setattr(p,key,[np.asarray(v) for v in val])
    else:setattr(p,key,np.asarray(val) if isinstance(val,list) else val)

 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as h:
  for t in range(start,min(start+cap,len(h['robot/qpos']))):
   raw=r/f'audit/observations/{ep}_{t+1}.npz';data=np.load(raw) if raw.exists() else None
   rgb={k:(data[k] if data is not None else cv2.cvtColor(cv2.imdecode(h[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB)) for k in h['cameras']};obs=Obs(q=h['robot/qpos'][t],rgb=rgb,instruction='')
   if data is not None:
    import hashlib
    assert np.array_equal(data['q'],obs.q)
    assert all(hashlib.sha256(rgb[k].tobytes()).hexdigest()==layer[t]['rgb_sha256'][k] for k in rgb)
   for p in [a,b]:p.t=t+1;p.last_target=layout.initial_target.copy() if t==0 else h['action/commanded'][t-1].copy()
   with contextlib.redirect_stdout(io.StringIO()):aa=a.act(obs)[0];bb=b.act(obs)[0]
   delta=float(max(abs(aa-bb)));rows.append(dict(tick=t,input_format='original_lossless' if data is not None else 'recorded_JPEG',parent_mode=a.mode,candidate_mode=b.mode,parent_error_rad=float(max(abs(aa-h['action/commanded'][t]))),command_difference_rad=delta))
   if delta>1e-7:break
 result=dict(card=cid,start_tick=start,original_state_restored=bool(start),legal_inputs_only=True,candidate_hash=candidate_hash(child),actual_offline_command_divergence=rows[-1]['command_difference_rad']>1e-7,first_tick=rows[-1]['tick'] if rows[-1]['command_difference_rad']>1e-7 else None,maximum_parent_reconstruction_error_rad=max(v['parent_error_rad'] for v in rows),parent_command=aa.tolist(),candidate_command=bb.tolist(),ACT_calls=0,rows=rows,events=events,scope='actual first-ball Policy shared RGB/q stream, original lossless samples where available and JPEG elsewhere; stop at first fork, no hypothetical postfork physics or truth')
 write(SP/f'acquisition_recovery_v1_{cid}_divergence.json',result);print(cid,result['first_tick'],result['maximum_parent_reconstruction_error_rad'],rows[-1]['command_difference_rad'],flush=True)
if __name__=='__main__':main(*sys.argv[1:])
