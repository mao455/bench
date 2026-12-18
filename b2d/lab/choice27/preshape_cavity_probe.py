"""Test whether pre-shaping distal fingers clears geometry without moving the capture cavity."""
import sys
import numpy as np,h5py
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry
from b2d.control import JointLayout
from .state import SP,CANDIDATES
from .surface_review import lows

def main():
    sys.path.insert(0,str(CANDIDATES/'surface_brake_v7'))
    from robot import Robot
    from tracking_guard import checked
    g=Geometry();robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');rows=[]
    for cid,ticks in [('R089',[400,418,425]),('R096',[400,430]),('C023',[400,435,443]),('C025',[400,440,448])]:
        card=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
        layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=layout.names;arm=layout.groups['right_arm'];ai=[names.index(n) for n in arm]
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            for tick in ticks:
                q=f['robot/qpos'][tick];nominal=f['action/commanded'][tick].astype(float);last=f['action/commanded'][tick-1].astype(float)
                d=dict(zip(names,map(float,nominal)));P=robot.pose(d);poses=g.poses(d);center=(poses['right_finger1_tip_link'][:3,3]+poses['right_finger2_tip_link'][:3,3])/2
                folded=nominal.copy()
                for finger in range(2,6):
                    folded[names.index(f'right_finger{finger}_joint3')]=.6
                    folded[names.index(f'right_finger{finger}_joint4')]=.5
                fp=g.poses(dict(zip(names,map(float,folded))));fc=(fp['right_finger1_tip_link'][:3,3]+fp['right_finger2_tip_link'][:3,3])/2
                goal=P[:3,3]+center-fc;seed=last[ai];lo=np.maximum(layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(layout.upper[ai]-1e-5,seed+.04)
                def residual(x):
                    dd=dict(zip(names,map(float,folded)));dd.update(zip(arm,x));T=robot.pose(dd)
                    return np.r_[T[:3,3]-goal,.12*Rotation.from_matrix(P[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
                fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);adjusted=folded.copy();adjusted[ai]=fit.x
                pp=g.poses(dict(zip(names,map(float,adjusted))));cp=(pp['right_finger1_tip_link'][:3,3]+pp['right_finger2_tip_link'][:3,3])/2
                valid,bad,samples=checked(g,names,q,adjusted)
                rows.append(dict(card=cid,tick=tick,nominal_finger_low_mm=(lows(g,names,nominal)*1000).tolist(),folded_gain_mm=((lows(g,names,folded)-lows(g,names,nominal))*1000).tolist(),compensated_gain_mm=((lows(g,names,adjusted)-lows(g,names,nominal))*1000).tolist(),folded_center_drift_mm=((fc-center)*1000).tolist(),compensated_center_residual_mm=float(np.linalg.norm(cp-center)*1000),arm_tracking_rad=float(np.max(abs(adjusted[ai]-q[ai]))),path_clear=valid,blocking=bad))
    write(SP/'preshape_cavity_probe.json',dict(rows=rows,scope='Legal measured/issued q and hand model only. Final-shape numerical alternatives, not actual ramp or successful grasp. Sphere/contact truth is not read.'))
    for row in rows:print(row)

if __name__=='__main__':main()
