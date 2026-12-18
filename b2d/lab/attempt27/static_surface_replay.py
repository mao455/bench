"""Replay original and persistent support validity on identical logged legal state."""
import sys,importlib.util,numpy as np
from types import SimpleNamespace
from b2d.lab.core import read,write,lines,PROJECT
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .signals import SP,card_source
from .state import CANDIDATES,candidate_hash

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main(cid):
 parent=CANDIDATES/'consensus_surface_v1';child=CANDIDATES/'static_support_v1';sys.path.insert(0,str(parent));from robot import Robot
 a=module('observed_surface_guard',parent/'surface_guard.py').SurfaceGuard();b=module('static_surface_guard',child/'surface_guard.py').SurfaceGuard();a.update=lambda *args:None;b.update=lambda *args:None
 c,r=card_source(cid,'attempt27');layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=Geometry()),robot=Robot(URDF));layers={v['tick']:v for v in lines(r/'audit/attempt27_layers.jsonl')};ev=[e for e in events(r,c['episodes'][0]) if e['skill_event']=='attempt27_surface_contract'];history=[];observed=None;rows=[]
 for e in ev:
  tick=e['tick'];row=layers[tick];reg=e.get('calibration');p.t=tick+1;p.last_target=np.array(row['last_command']);q=np.array(row['q']);obs=Obs(q=q,rgb={},instruction='')
  if tick%5==0 and reg and reg.get('available'):
   history.append((tick,np.array(reg['plane_corrected'])));history=history[-3:];observed=tick
  for guard in [a,b]:guard.history=list(history);guard.observed_tick=observed;guard.registration=reg
  pre=[v for v in row['layers'] if v['layer']=='preshape_base.Policy'];nominal=np.array(pre[-1]['command'])
  logged=[v for v in row['layers'] if v['layer']=='margin_base.Policy'] or [row['layers'][-1]];original=np.array(logged[-1]['command'])
  aa,ar=a.apply(p,obs,nominal,tick);bb,br=b.apply(p,obs,nominal,tick);delta=float(np.max(abs(aa-bb)));error=float(np.max(abs(aa-original)));rows.append(dict(tick=tick,command_difference_rad=delta,parent_reconstruction_error_rad=error,parent=ar,candidate=br))
  if delta>1e-7:
   result=dict(candidate_hash=candidate_hash(child),legal_inputs_only=True,actual_offline_command_divergence=True,first_tick=tick,parent_command=aa.tolist(),candidate_command=bb.tolist(),q=q.tolist(),last_command=p.last_target.tolist(),maximum_parent_reconstruction_error_rad=max(v['parent_reconstruction_error_rad'] for v in rows),rows=rows,ACT_calls=0,scope='actual same support-boundary function, original pre-guard proposals/q/command history and logged legal RGB model state; no future or truth input; stop at first different instruction')
   write(SP/f'static_support_v1_{cid}_divergence.json',result);print(cid,tick,delta,result['maximum_parent_reconstruction_error_rad'],flush=True);return result
 result=dict(candidate_hash=candidate_hash(child),legal_inputs_only=True,actual_offline_command_divergence=False,rows=rows,ACT_calls=0);write(SP/f'static_support_v1_{cid}_divergence.json',result);print(cid,'no fork',flush=True);return result
if __name__=='__main__':main(sys.argv[1])
