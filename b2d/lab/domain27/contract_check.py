"""Offline numeric/action contract on recorded legal inputs; not a task experiment."""
import sys,importlib.util,numpy as np,h5py,cv2
from pathlib import Path
from .history import estimator
from b2d.lab.core import *
from b2d.control import JointLayout,Obs

def check(candidate):
 candidate=Path(candidate).resolve();base=estimator(candidate)
 spec=importlib.util.spec_from_file_location('checked_policy',candidate/'policy.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 p=mod.Policy.__new__(mod.Policy);p.__dict__.update(base.__dict__);p.native=None;p.reset()
 run=LAB/'runs/20261217_142449_835b6629';layout=JointLayout.from_dict(read(run/'audit/layout_episode_001621.json'));p.layout=layout;p.last_target=layout.initial_target.copy()
 rec=next((run/'recordings').rglob('*.hdf5'));changed=0;peak=0
 with h5py.File(rec) as f:
  for t in range(30,100):
   q=f['robot/qpos'][t];ref=f['action/commanded'][t].astype(np.float32);rgb={c:cv2.cvtColor(cv2.imdecode(f['cameras/'+c+'/rgb'][t],1),cv2.COLOR_BGR2RGB) for c in ('cam_wrist_left','cam_wrist_right')};obs=Obs(q,rgb,'Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.');p.t=t+1;p.raw_proposal=ref.copy()
   target=p.modify(obs,ref);packed=layout.pack(layout.unpack(target));assert packed.shape==q.shape and packed.dtype==np.float32 and np.isfinite(packed).all()
   assert np.all(packed>=layout.lower) and np.all(packed<=layout.upper)
   peak=max(peak,float(np.max(abs(packed-p.last_target))));changed+=bool(np.max(abs(packed-ref))>1e-5);p.last_target=packed.copy()
 return {'candidate':str(candidate),'contract_frames':70,'changed_frames':changed,'all_named_absolute_targets_finite_bounded':True,'max_step_rad':peak,'evidence':'recorded q/RGB and stub ACT commands; not inference equivalence or closed-loop success','limitation':'off-policy recorded state; solver output cannot establish grasp'}
if __name__=='__main__':
 r=check(sys.argv[1]);write(study_path('domain27')/('contract_'+Path(sys.argv[1]).name+'.json'),r);print(json.dumps(r))
