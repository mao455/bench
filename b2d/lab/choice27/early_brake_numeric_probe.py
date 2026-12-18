"""Check the first legal warning state before selecting a physical brake experiment."""
import sys,numpy as np,h5py
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.control import JointLayout
from .state import SP

def main():
 sys.path.insert(0,str(PROJECT/'research/work/choice27/B/rep1/frozen_v31'))
 from robot import Robot
 from path_geometry import Geometry
 from tracking_guard import checked
 path=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(path);G=Geometry(path);development=read(SP/'residual_boundary_development.json');out=[]
 for rec in development['rows']:
  if rec['card'] not in ['R089','R090','R096','R101','C006']:continue
  cid=rec['card'];tick=rec['first_prediction']['input_cutoff_tick'];c=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];l=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));arm=l.groups['right_arm'];ai=[l.names.index(n) for n in arm]
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][tick];last=f['action/commanded'][tick-1];nominal=f['action/commanded'][tick]
  P=robot.pose(dict(zip(l.names,map(float,q))));N=robot.pose(dict(zip(l.names,map(float,nominal))));goal=N[:3,3].copy();goal[2]=max(goal[2],P[2,3]+.010);seed=last[ai].astype(float);lo=np.maximum(l.lower[ai]+1e-5,seed-.04);hi=np.minimum(l.upper[ai]-1e-5,seed+.04)
  def residual(x):
   trial=dict(zip(l.names,map(float,nominal)));trial.update(zip(arm,x));T=robot.pose(trial);return np.r_[T[:3,3]-goal,.10*Rotation.from_matrix(N[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
  fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);target=nominal.copy();target[ai]=fit.x;valid,bad,count=checked(G,l.names,q,target);T=robot.pose(dict(zip(l.names,map(float,target))));out.append(dict(card=cid,tick=tick,old_target_palm_z_m=float(N[2,3]),measured_palm_z_m=float(P[2,3]),new_target_palm_z_m=float(T[2,3]),first_command_difference_rad=float(np.max(abs(target-nominal))),arm_tracking_rad=float(np.max(abs(target[ai]-q[ai]))),nominal_path_clear=valid,blocking=bad,path_samples=count,warning_lead_diagnostic_ticks=rec['lead_ticks']));print(out[-1])
 write(SP/'early_brake_numeric_probe.json',dict(rows=out,scope='numerical legal q and original current ACT proposal, no successful physical brake asserted'))
if __name__=='__main__':main()
