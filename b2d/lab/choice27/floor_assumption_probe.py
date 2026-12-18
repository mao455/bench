"""Decompose the failed fixed-palm floor into hand-shape and wrist-orientation effects."""
import sys,numpy as np,h5py
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry,events
from b2d.control import JointLayout
from .state import SP

def main(cid):
 sys.path.insert(0,str(PROJECT/'research/work/choice27/B/rep1/residual_brake_v5'));from robot import Robot;from tracking_guard import checked
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];l=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));G=Geometry();robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');ev=events(run,ep);trigger=next(r for r in ev if r['skill_event']=='choice27_residual_brake_trigger');start=trigger['tick'];arm=l.groups['right_arm'];ai=[l.names.index(n) for n in arm];rows=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  q0=f['robot/qpos'][start];P0=robot.pose(dict(zip(l.names,map(float,q0))));R0=P0[:3,:3];poses0=G.poses(dict(zip(l.names,map(float,q0))))
  def lows(poses,palm,R_override=None,z_override=None):
   out=[]
   for finger in range(1,6):
    zs=[]
    for name,(v,_) in zip(G.names,G.meshes):
     if not name.startswith(f'right_finger{finger}_'):continue
     points=v@poses[name][:3,:3].T+poses[name][:3,3]
     if R_override is not None:points=((points-palm[:3,3])@palm[:3,:3])@R_override.T+palm[:3,3]
     if z_override is not None:points[:,2]+=z_override-palm[2,3]
     zs.append(float(points[:,2].min()))
    out.append(min(zs))
   return np.array(out)
  observed_floor=lows(poses0,P0)+.010
  for tick in [start,start+2,start+4,start+6,start+8,start+10]:
   q=f['robot/qpos'][tick];a=f['action/commanded'][tick];last=f['action/commanded'][tick-1];d=dict(zip(l.names,map(float,a)));P=robot.pose(d);poses=G.poses(d);low=lows(poses,P);frozenRlow=lows(poses,P,R_override=R0);floor_raise=max(0.,float(np.max(observed_floor-low)));alternatives=[]
   for mode,goal,R in [('surface_floor',P[:3,3]+[0,0,floor_raise],P[:3,:3]),('freeze_warning_orientation',P[:3,3].copy(),R0)]:
    seed=last[ai].astype(float);lo=np.maximum(l.lower[ai]+1e-5,seed-.04);hi=np.minimum(l.upper[ai]-1e-5,seed+.04)
    def residual(x):
     dd=d.copy();dd.update(zip(arm,x));T=robot.pose(dd);return np.r_[T[:3,3]-goal,.12*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
    fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);target=a.copy();target[ai]=fit.x;valid,bad,n=checked(G,l.names,q,target);tp=G.poses(dict(zip(l.names,map(float,target))));T=robot.pose(dict(zip(l.names,map(float,target))));alternatives.append(dict(mode=mode,first_target_difference_rad=float(np.max(abs(target-a))),tracking_rad=float(np.max(abs(target[ai]-q[ai]))),position_residual_mm=float(np.linalg.norm(T[:3,3]-goal)*1000),orientation_residual_rad=float(np.linalg.norm(Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec())),finger_low_mm=(lows(tp,T)*1000).tolist(),path_clear=valid,blocking=bad))
   rows.append(dict(tick=tick,issued_palm_z_mm=float(P[2,3]*1000),issued_low_mm=(low*1000).tolist(),same_hand_frozen_wrist_low_mm=(frozenRlow*1000).tolist(),surface_floor_correction_mm=floor_raise*1000,alternatives=alternatives))
 out=dict(card=cid,trigger_tick=start,per_finger_model_floor_mm=(observed_floor*1000).tolist(),rows=rows,scope='all q/issued commands, actual hand model, stored warning pose; floor is a conservative feedback reference, not observed table/contact surface; numeric only')
 write(SP/f'{cid}_floor_assumption_probe.json',out)
 for r in rows:print(r)
if __name__=='__main__':main(sys.argv[1])
