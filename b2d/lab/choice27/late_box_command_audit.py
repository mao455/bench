"""First box-permission command compared with immutable parent production code."""
import os,sys
import h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def original_command(e,layout):
 directory=CANDIDATES/'rotation_view_v24';sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex');import first_ball
 p=first_ball.Policy(layout);t=e['input_cutoff_tick'];state=e['state'];arrays={'C','B','goal','carry_local','capture_R','cart_ref','cart_step','last_center','velocity','route_target','held_local','lift_origin','start_R','box_anchor'}
 for k,v in state.items():setattr(p,k,None if v is None else np.asarray(v) if k in arrays else v)
 p.box_history=[(stamp,np.asarray(center)) for stamp,center in state['box_history']];p.age=state['age']-1;p.t=t+1;p.last_target=np.asarray(e['previous_target'],np.float32);ball=e['ball_observation'];ball=None if ball is None else dict(ball,center=np.asarray(ball['center']));legacy=e['legacy_proposal'];legacy=None if legacy is None else dict(legacy,center=np.asarray(legacy['center']));first_ball.orange=lambda *a,**k:ball;first_ball.wrist_ball=lambda *a,**k:None;first_ball.multiview=lambda *a,**k:None;p.box_tracker.update=lambda *a,**k:legacy;p.event=lambda *a,**k:None;rgb={n:np.zeros((1,1,3),np.uint8) for n in ['cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right']};target=p.act(Obs(q=np.asarray(e['q_measured']),rgb=rgb,instruction=''))[0];return target,p.mode


def audit(cid):
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];forecasts=[e for e in events(root,c['episodes'][0]) if e['skill_event']=='choice27_late_box_prediction']
 if not forecasts:return dict(status='not_reached',rows=[])
 layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));e=forecasts[0];t=e['input_cutoff_tick'];original,mode=original_command(e,layout)
 with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:actual=f['action/commanded'][t]
 delta=abs(original-actual);j=int(np.argmax(delta));row=dict(tick=t,enabled=e['enabled'],max_same_input_command_difference_rad=float(delta[j]),joint=layout.names[j],original_target=original.tolist(),actual_target=actual.tolist(),original_next_mode=mode,first_permission_decision=True)
 out=dict(card=cid,status='verified' if e['enabled'] or delta[j]<1e-6 else 'shadow_mismatch',rows=[row],original_source_sha256=sha(CANDIDATES/'rotation_view_v24/first_ball.py'),scope='Immutable parent first_ball.Policy.act at the FIRST permission decision, exact logged legal ball/box outputs, current q and issued command. If no immediate command difference, later state divergence is not silently attributed. No child physical counterfactual inferred.');write(SP/f'{cid}_late_box_command_audit.json',out);return out
if __name__=='__main__':print(audit(sys.argv[1]))
