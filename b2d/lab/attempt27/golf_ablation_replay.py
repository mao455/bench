"""Production golf correction and preshape replay using actual legal layer inputs."""
import sys,numpy as np
from types import SimpleNamespace
from b2d.lab.core import read,write,lines
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,CANDIDATES,candidate_hash
from .signals import card_source
from .golf_admission import admit

def main(cid):
 parent=CANDIDATES/'support_source_v1';child=CANDIDATES/'golf_overlay_ablation_v1';sys.path.insert(0,str(parent));import preshape_parent as module
 from preshape import Preshape
 from robot import Robot
 from vision import world
 c,r=card_source(cid,'attempt27');ep=c['episodes'][0];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));ev=events(r,ep);lat={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_prospective'};issued={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_issued_command'};layers={v['tick']:v for v in lines(r/'audit/attempt27_layers.jsonl')};robot=Robot(URDF);g=Geometry();shapes=[Preshape(),Preshape()];results=[]
 module.Parent.act=lambda self,obs:self.nominal_action[None,:].copy()
 for t,e in lat.items():
  if t<400:continue
  row=layers[t];state=row['legal_controller_state_before_observe'];base=[v for v in row['layers'] if v['layer'].startswith('transport_base.')]
  if len(base)!=1:raise ValueError('Missing actual ACT/tracking boundary')
  q=np.asarray(row['q']);obs=Obs(q=q,rgb={},instruction='');P=robot.pose(dict(zip(layout.names,map(float,q))));height=e.get('support_palm_height_m');plane=None if height is None else np.array([0.,0.,world(P[:3,3])[2]-height]);d=None if e.get('center_m') is None else dict(center=np.asarray(e['center_m']),source=e['center_source'],age_ticks=e['observation_age_ticks']);outputs=[]
  for index in range(2):
   p=module.Policy.__new__(module.Policy);p.__dict__.update(state);p.layout=layout;p.robot=robot;p.routes=SimpleNamespace(geometry=g);p.t=t+1;p.last_target=np.asarray(row['last_command']);p.golf_correction=np.asarray(state['golf_correction']);p.golf_local=np.asarray(read(parent/'capture_prior.json')['held_center_local_m']);p.actor_decision={};p.downstream_stopped=False;p.measured_step=issued.get(t,{}).get('actual_delta_rad');p.nominal_action=np.asarray(base[0]['command']);p.event=lambda *args,**kw:None;p.golf_observer=SimpleNamespace(plane=plane,update=lambda tick,rgb,anchor,d=d,index=index:admit(tick,d)[0] if index else d)
   command=module.Policy.act(p,obs)[0].astype(float);raw=np.asarray(row['clipped_proposal']);command=shapes[index].step(p,obs,command,raw);outputs.append(command.astype(np.float32))
  original=np.asarray(row['issued']);error=float(np.max(abs(outputs[0]-original)));difference=float(np.max(abs(outputs[0]-outputs[1])));results.append(dict(tick=t,parent_reconstruction_error_rad=error,difference_rad=difference))
  if difference>1e-7:break
 result=dict(card=cid,candidate_hash=candidate_hash(child),rows=results,legal_inputs_only=True,ACT_calls=0,maximum_parent_reconstruction_error_rad=max((x['parent_reconstruction_error_rad'] for x in results),default=None),actual_offline_command_divergence=bool(results and results[-1]['difference_rad']>1e-7 and max(x['parent_reconstruction_error_rad'] for x in results)<1e-6),first_tick=results[-1]['tick'] if results and results[-1]['difference_rad']>1e-7 else None,scope='actual pre-golf ACT/tracking layer, logged legal observation and current support-height scalar, actual production golf Policy and Preshape; no detector or ACT rerun; stop at first final-command fork; horizontal plane is only an equivalent reconstruction of the logged current height')
 if results:result.update(parent_command=outputs[0].tolist(),candidate_command=outputs[1].tolist())
 write(SP/f'golf_overlay_ablation_v1_{cid}_divergence.json',result);print(cid,result['first_tick'],result['maximum_parent_reconstruction_error_rad'],results[-1]['difference_rad'] if results else None,flush=True)
if __name__=='__main__':main(sys.argv[1])
