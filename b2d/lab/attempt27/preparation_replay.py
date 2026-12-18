"""Real parent/candidate Preshape on recorded legal inputs, stop at first fork."""
import sys,importlib.util,numpy as np
from types import SimpleNamespace
from b2d.control import JointLayout,Obs
from b2d.lab.core import read,write,lines
from b2d.lab.reach27.geometry import events,Geometry,URDF
from .signals import card_source,SP
from .state import CANDIDATES,candidate_hash

def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main(cid):
 parent=CANDIDATES/'consensus_surface_v1';child=CANDIDATES/'preparation_exit_v1';sys.path.insert(0,str(child));from robot import Robot
 a=module('reference_preshape',parent/'preshape.py').Preshape();b=module('canceled_preshape',child/'preshape.py').Preshape();c,r=card_source(cid,'attempt27');ev=events(r,c['episodes'][0]);shape=[e for e in ev if e['skill_event']=='choice27_preshape_command'];lat={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_prospective'};layers={e['tick']:e for e in lines(r/'audit/attempt27_layers.jsonl')};layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=Geometry()),robot=Robot(URDF),golf_local=np.array(read(child/'capture_prior.json')['held_center_local_m']),golf_done=False);out=[];logged=[]
 p.event=lambda name,**kw:logged.append(dict(tick=p.t-1,event=name,**kw));p.golf_observer=SimpleNamespace(memory=SimpleNamespace(select=lambda tick,anchor:None))
 for e in shape:
  t=e['tick'];row=layers[t];d=lat.get(t,{});p.t=t+1;p.last_target=np.asarray(row['last_command']);obs=Obs(q=np.asarray(row['q']),rgb={},instruction='');p.golf_done=bool(d.get('first_low_cycle_finished'))
  value=None if d.get('center_m') is None else dict(center=np.asarray(d['center_m']),age_ticks=d['observation_age_ticks']);p.golf_observer.memory.select=lambda tick,anchor,v=value:v
  nominal=np.array(e['preoverride_nominal']);raw=np.array(e['raw_ACT_proposal']);aa=a.step(p,obs,nominal,raw);bb=b.step(p,obs,nominal,raw);delta=float(max(abs(aa-bb)));actual=next((v['command'] for v in row['layers'] if v['layer']=='preshape_base.Policy'),row['issued']);error=float(max(abs(aa-actual)));out.append(dict(tick=t,delta_rad=delta,parent_reconstruction_error_rad=error,candidate_reconstruction_error_rad=float(max(abs(bb-actual)))))
  if delta>1e-7:break
 result=dict(card=cid,candidate_hash=candidate_hash(child),legal_inputs_only=True,actual_offline_command_divergence=bool(out and out[-1]['delta_rad']>1e-7),first_tick=out[-1]['tick'] if out and out[-1]['delta_rad']>1e-7 else None,maximum_parent_reconstruction_error_rad=max((x['parent_reconstruction_error_rad'] for x in out),default=None),maximum_candidate_reconstruction_error_rad=max((x['candidate_reconstruction_error_rad'] for x in out),default=None),rows=out,events=[v for v in logged if v['event']=='attempt27_preparation_contract'],parent_command=aa.tolist() if out else None,candidate_command=bb.tolist() if out else None,ACT_calls=0,final_finger_preservation='inherited surface guard changes arm coordinates only, retaining the candidate distal target even if its own arm correction is rejected; all original preshape path checks executed',scope='actual shared Preshape boundary, original clipped ACT proposal/preoverride command/q/legal visual memory; stop at first changed instruction, no physical improvement inferred')
 write(SP/f'preparation_exit_v1_{cid}_divergence.json',result);print(cid,result['first_tick'],result['maximum_parent_reconstruction_error_rad'],out[-1]['delta_rad'] if out else None,flush=True)
if __name__=='__main__':main(sys.argv[1])
