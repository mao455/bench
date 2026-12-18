"""Legal-state numeric counterfactual for a cavity-moving closure; no simulator truth."""
import sys
import numpy as np,h5py
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import events
from .state import SP

def main(cid):
 sys.path.insert(0,str(PROJECT/'research/work/choice27/B/rep1/reference_advance_v2r'))
 from robot import Robot
 from path_geometry import Geometry
 from tracking_guard import checked
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];l=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));path=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(path);g=Geometry(path);ev=events(run,ep);start=next(r['tick'] for r in ev if r['skill_event']=='choice27_capture_transition' and r['next']=='close');end=next(r['tick'] for r in ev if r['skill_event']=='choice27_capture_transition' and r['next']=='trial_lift')-1;commands={r['tick']:r for r in ev if r['skill_event']=='choice27_independent_command'};C=np.array(commands[start]['sphere_m']);arm=l.groups['right_arm'];ai=[l.names.index(n) for n in arm];rows=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  qa=f['robot/qpos'][start];qb=f['robot/qpos'][end];a=f['action/commanded'][end]
  da=dict(zip(l.names,map(float,qa)));db=dict(zip(l.names,map(float,qb)));P=robot.pose(db);R=P[:3,:3]
  def midpoint(q):return (robot.pose(q,'right_finger1_tip_link')[:3,3]+robot.pose(q,'right_finger2_tip_link')[:3,3])/2
  ma=midpoint(da);mb=midpoint(db);local=R.T@(mb-P[:3,3]);goal=C-R@local;seed=qb[ai];lo=l.lower[ai]+1e-5;hi=l.upper[ai]-1e-5
  def residual(x):
   q=db.copy();q.update(zip(arm,x));T=robot.pose(q);return np.r_[T[:3,3]-goal,.12*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.0001*(x-seed)]
  fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=100,ftol=1e-10,gtol=1e-10,xtol=1e-10);target=qb.copy();target[ai]=fit.x;valid,bad,n=checked(g,l.names,qb,target);poses=g.poses(dict(zip(l.names,map(float,target))));low=min(float((v@poses[name][:3,:3].T+poses[name][:3,3])[:,2].min()) for name,(v,_) in zip(g.names,g.meshes) if name.startswith('right_finger'))
  tipa=np.array([robot.pose(da,f'right_finger{i}_tip_link')[:3,3] for i in [1,2]]);tipb=np.array([robot.pose(db,f'right_finger{i}_tip_link')[:3,3] for i in [1,2]]);axis=(tipa[1]-tipa[0]);axis/=np.linalg.norm(axis);delta=tipb-tipa
  out=dict(card=cid,start_tick=start,end_tick=end,observed_center_m=C.tolist(),midpoint_before_m=ma.tolist(),midpoint_after_m=mb.tolist(),cavity_drift_mm=float(np.linalg.norm(mb-ma)*1000),closing_axis_world=axis.tolist(),finger_axial_displacement_mm=(delta@axis*1000).tolist(),gap_change_along_start_axis_mm=float(((tipb[1]-tipb[0])-(tipa[1]-tipa[0]))@axis*1000),tangential_midpoint_drift_mm=float(np.linalg.norm((mb-ma)-axis*((mb-ma)@axis))*1000),observed_center_offset_before_mm=float(np.linalg.norm(ma-C)*1000),observed_center_offset_after_mm=float(np.linalg.norm(mb-C)*1000),alternative=dict(kind='arm follows closing-finger cavity',palm_goal_m=goal.tolist(),endpoint_error_mm=float(np.linalg.norm(residual(fit.x)[:3])*1000),max_arm_change_rad=float(np.max(abs(fit.x-seed))),nominal_path_clear=valid,blocking_pairs=bad,path_samples=n,minimum_finger_z_m=low,observed_support_z_m=commands[end]['support_z_m']),scope='q,command,URDF and previously RGB-derived sphere only; offline possible action, not physical grasp success')
 write(SP/f'{cid}_closure_probe.json',out);print(out)
if __name__=='__main__':main(sys.argv[1])
