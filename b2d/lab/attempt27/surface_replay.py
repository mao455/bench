"""Same boundary function on legal recorded inputs; stop at first changed command."""
import sys,cv2,h5py,numpy as np
from types import SimpleNamespace
from b2d.lab.core import PROJECT,LAB,write,read
from b2d.control import Obs,JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF
from .signals import SP,card_source
from .state import CANDIDATES,candidate_hash

def run(cid,method="surface_domain_v1",study="choice27"):
 path=CANDIDATES/method;sys.path.insert(0,str(path))
 from surface_guard import SurfaceGuard
 from robot import Robot
 c,r=card_source(cid,study);layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=SimpleNamespace(layout=layout,robot=Robot(URDF),routes=SimpleNamespace(geometry=Geometry()));guard=SurfaceGuard();rows=[]
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:
  for tick in range(400,min(750,len(f['robot/qpos']))):
   rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};q=f['robot/qpos'][tick];p.last_target=f['action/commanded'][tick-1];nominal=f['action/commanded'][tick].astype(float);obs=Obs(q=q,rgb=rgb,instruction='')
   b,report=guard.apply(p,obs,nominal,tick);delta=float(np.max(np.abs(b-nominal)));rows.append(dict(tick=tick,difference_rad=delta,report=report))
   if delta>1e-7:
    write(SP/f'{method}_{cid}_first_divergence.json',dict(candidate_hash=candidate_hash(path),legal_inputs_only=True,actual_offline_command_divergence=True,first_tick=tick,q=q.tolist(),last_command=p.last_target.tolist(),parent_command=nominal.tolist(),candidate_command=b.tolist(),rows=rows,scope='same final-boundary function used by actual controller; original recorded parent target and q; stop at first fork, not a child trajectory'));print(cid,tick,delta,report['nominal_clearance_m'],report['final_clearance_m']);return
 write(SP/f'{method}_{cid}_first_divergence.json',dict(candidate_hash=candidate_hash(path),legal_inputs_only=True,actual_offline_command_divergence=False,rows=rows));print(cid,'no fork')
if __name__=='__main__':run(*sys.argv[1:])
