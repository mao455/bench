"""Independent actual frozen-parent command at recorded rotation-view decision."""
import sys
from types import SimpleNamespace
import h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def audit(cid):
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);forecasts=[e for e in ev if e['skill_event']=='choice27_rotation_view_prediction']
 if not forecasts:return dict(status='not_reached',rows=[])
 sys.path.insert(0,str(CANDIDATES/'wrist_view_v23'))
 from geometric_capture import Capture
 from robot import Robot
 from routes import Routes
 urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));prior=read(CANDIDATES/'wrist_view_v23/capture_prior.json');source=next((root/'recordings').rglob('*.hdf5'));rows=[]
 with h5py.File(source) as f:
  for e in forecasts:
   t=e['input_cutoff_tick'];s=e['capture_state'];d=s['detector_selected'];d=None if d is None else dict(d,center=np.asarray(d['center']));detector=SimpleNamespace(plane=None if s['plane'] is None else np.asarray(s['plane']),memory=SimpleNamespace(select=lambda *args:d),update=lambda *args:d)
   p=SimpleNamespace(t=t+1,robot=robot,routes=routes,layout=layout,last_target=np.asarray(e['previous_target'],np.float32),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),act_queries=0,measured_step=0.,event=lambda *args,**kwargs:None);obs=Obs(q=f['robot/qpos'][t],rgb={},instruction='');cap=Capture(p,obs)
   for k in ['R','local','goal','center','plane','yaw_target','yaw_R']:
    name='C' if k=='center' else k
    setattr(cap,name,None if s[k] is None else np.asarray(s[k]))
   cap.hand=dict(s['hand']);cap.Ctick=s['center_tick'];cap.phase=s['phase'];cap.age=s['age']-1;cap.total=s['total']-1;cap.yaw_start=s['yaw_start'];cap.yaw_decided=True;parent=cap.step(obs);actual=f['action/commanded'][t];delta=abs(parent-actual);j=int(np.argmax(delta));assert cap.done and cap.reason=='sphere_observation_expired_after_rotation'
   rows.append(dict(tick=t,enabled=e['enabled'],selected=e['selected'] is not None,max_same_input_command_difference_rad=float(delta[j]),joint=layout.names[j],original_command=parent.tolist(),actual_command=actual.tolist(),original_done=cap.done,original_reason=cap.reason))
 out=dict(card=cid,status='verified',rows=rows,source_sha256=sha(source),scope='Actual immutable wrist_view_v23 Capture.step on exact logged current legal state; parent feedback after fork is never simulated. No ACT query. Loaded parent module must be isolated from candidate imports.');write(SP/f'{cid}_rotation_view_command_audit.json',out);return out
if __name__=='__main__':print(audit(sys.argv[1]))
