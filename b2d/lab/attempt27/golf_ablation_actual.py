"""Same-step parent/candidate command attribution on actual ablation trajectories."""
import sys,copy,numpy as np
from types import SimpleNamespace
from b2d.lab.core import read,write,lines,sha,PROJECT
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,CANDIDATES
from .signals import card_source
from .golf_admission import admit

def main(cid):
 parent=CANDIDATES/'support_source_v1';sys.path.insert(0,str(parent));import preshape_parent as module
 from preshape import Preshape
 from robot import Robot
 from vision import world
 c,r=card_source(cid,'attempt27');ep=c['episodes'][0];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));ev=events(r,ep);lat={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_prospective'};removed={e['tick']:e for e in ev if e['skill_event']=='attempt27_golf_admission'};issued={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_issued_command'};layers={v['tick']:v for v in lines(r/'audit/attempt27_layers.jsonl')};robot=Robot(URDF);g=Geometry();actual_shape=Preshape();results=[];first_command=None
 module.Parent.act=lambda self,obs:self.nominal_action[None,:].copy()
 for t,e in lat.items():
  if t<400:continue
  row=layers[t];state=row['legal_controller_state_before_observe'];base=[v for v in row['layers'] if v['layer'].startswith('transport_base.')]
  if len(base)!=1:raise ValueError('Missing actual pre-golf command boundary')
  q=np.asarray(row['q']);obs=Obs(q=q,rgb={},instruction='');P=robot.pose(dict(zip(layout.names,map(float,q))));height=e.get('support_palm_height_m');plane=None if height is None else np.array([0.,0.,world(P[:3,3])[2]-height]);admission=removed.get(t,{});d=None if admission.get('center') is None else dict(center=np.asarray(admission['center']),source=admission['source'],age_ticks=admission['age_ticks']);outputs=[];shapes=[copy.deepcopy(actual_shape),actual_shape];predictions=[]
  for index in range(2):
   p=module.Policy.__new__(module.Policy);p.__dict__.update(state);p.layout=layout;p.robot=robot;p.routes=SimpleNamespace(geometry=g);p.t=t+1;p.last_target=np.asarray(row['last_command']);p.golf_correction=np.asarray(state['golf_correction']);p.golf_local=np.asarray(read(parent/'capture_prior.json')['held_center_local_m']);p.actor_decision={};p.owned=False;p.downstream=True;p.bridge_done=True;p.downstream_stopped=False;p.measured_step=issued.get(t,{}).get('actual_delta_rad');p.nominal_action=np.asarray(base[0]['command']);logged=[];p.event=lambda name,**kw:logged.append((name,kw));p.golf_observer=SimpleNamespace(plane=plane,update=lambda tick,rgb,anchor,d=d,index=index:admit(tick,d)[0] if index else d)
   command=module.Policy.act(p,obs)[0].astype(float)
   if row['clipped_proposal'] is not None:command=shapes[index].step(p,obs,command,np.asarray(row['clipped_proposal']))
   outputs.append(command.astype(np.float32));predictions.append(next((v for n,v in logged if n=='golf_lateral_prospective'),{}))
  if first_command is None and np.max(abs(outputs[0]-outputs[1]))>1e-7:
   first_command=dict(tick=t,changed_joints=[dict(joint=name,parent_proposal=float(outputs[0][i]),issued=float(outputs[1][i]),difference=float(outputs[1][i]-outputs[0][i])) for i,name in enumerate(layout.names) if abs(outputs[1][i]-outputs[0][i])>1e-7])
  error=float(np.max(abs(outputs[1]-np.asarray(row['issued']))));difference=float(np.max(abs(outputs[0]-outputs[1])));results.append(dict(tick=t,candidate_reconstruction_error_rad=error,difference_rad=difference,parent_feedback_eligible=predictions[0].get('condition')=='conditions_met',parent_feedback_changed=predictions[0].get('command_changed',False)))
 changes=[x['tick'] for x in results if x['difference_rad']>1e-7];result=dict(card=cid,first_command=first_command,rows=results,frames=len(results),maximum_candidate_reconstruction_error_rad=max((x['candidate_reconstruction_error_rad'] for x in results),default=None),eligible_feedback_frames=sum(x['parent_feedback_eligible'] for x in results),changed_ticks=changes,actual_new_command_frames=len(changes),first_tick=changes[0] if changes else None,ACT_calls=0,gate_sha256=sha(PROJECT/'b2d/lab/attempt27/golf_admission.py'),scope='production golf correction and preshape on actual child state, original observer return logged before removal, actual candidate reconstruction; parent is a one-step same-input counterfactual only, not a parent rollout')
 write(SP/f'{cid}_golf_actual_attribution.json',result);print(cid,{k:v for k,v in result.items() if k not in ['rows','changed_ticks']},flush=True)
if __name__=='__main__':main(sys.argv[1])
