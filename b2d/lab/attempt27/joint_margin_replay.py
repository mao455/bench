"""Actual final-boundary replay: a new finger decision without another ACT call."""
import sys,cv2,h5py,numpy as np
from types import SimpleNamespace
from b2d.control import Obs,JointLayout
from b2d.lab.core import read,write,lines
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,CANDIDATES,candidate_hash
from .signals import card_source
from .joint_interior_boundary import apply

def main(cid):
 method='joint_interior_v1';path=CANDIDATES/method;sys.path.insert(0,str(path))
 from surface_guard import SurfaceGuard
 from robot import Robot
 c,r=card_source(cid,'attempt27');layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'))
 arrived={v['tick'] for v in events(r,c['episodes'][0]) if v['skill_event']=='attempt27_surface_contract'};p=SimpleNamespace(layout=layout,robot=Robot(URDF),routes=SimpleNamespace(geometry=Geometry()),surface_guard=SurfaceGuard());rows=[]
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:
  for tick in range(400,len(f['robot/qpos'])):
   if tick not in arrived:continue
   p.t=tick+1;p.last_target=f['action/commanded'][tick-1];q=f['robot/qpos'][tick];nominal=f['action/commanded'][tick]
   rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};obs=Obs(q=q,rgb=rgb,instruction='');p.surface_guard.update(p,obs,tick)
   target,report=apply(p,obs,nominal,f['robot/qpos'][tick-1]);delta=float(np.max(abs(target-nominal)));rows.append(dict(tick=tick,delta_rad=delta,report=report))
   if delta>1e-7:
    result=dict(candidate_hash=candidate_hash(path),legal_inputs_only=True,actual_offline_command_divergence=True,first_tick=tick,parent_command=nominal.tolist(),candidate_command=target.tolist(),q=q.tolist(),rows=rows,ACT_calls=0,scope='shared final-boundary apply on actual logged legal parent inputs, stop at first different command; no physical improvement inferred')
    write(SP/f'{method}_{cid}_divergence.json',result);print(cid,tick,delta);return result
 result=dict(candidate_hash=candidate_hash(path),legal_inputs_only=True,actual_offline_command_divergence=False,rows=rows);write(SP/f'{method}_{cid}_divergence.json',result);return result
if __name__=='__main__':main(sys.argv[1])
