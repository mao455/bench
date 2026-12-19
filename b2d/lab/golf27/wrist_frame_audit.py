"""Offline check of nominal wrist-camera convention against recorded audit poses.

Recorded poses are used ONLY to audit the nominal model, never as observer inputs.
"""
import sys,numpy as np,h5py
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import URDF
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));from robot import Robot
    from vision import BASE_R,BASE_T
    robot=Robot(URDF);source=PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1/wrist_nominal_prior.json';prior=read(source)['camera'];mount=np.eye(4);mount[:3,:3]=Rotation.from_euler('xyz',prior['offset_rpy']).as_matrix();mount[:3,3]=prior['offset_xyz'];raw_from_optical=np.array([[0,0,1],[-1,0,0],[0,-1,0]]);rows=[]
    for cid in ['G007','G021','G022']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');src=next((run/'recordings').rglob('*.hdf5'));e=next(e for e in lines(run/'audit/attempt27_layers.jsonl') if e.get('ACT_network_output') and e['legal_controller_state_before_observe'].get('bridge_done'));t=e['tick'];nominal=robot.pose(dict(zip(layout['active_joint_names'],e['q'])),prior['parent_link'])@mount;world=np.eye(4);world[:3,:3]=BASE_R@nominal[:3,:3];world[:3,3]=BASE_R@nominal[:3,3]+BASE_T
        with h5py.File(src) as f:
            group=f['cameras/cam_wrist_right'];key='extrinsic_world_from_cam'
            if key not in group:
                row=dict(card=cid,tick=t,status='unknown_missing_recorded_camera_pose',recorded_camera_keys=list(group.keys()));rows.append(row);print(row,flush=True);continue
            stored=group[key];actual=np.array(stored[t] if stored.ndim==3 else stored[:]);position=float(np.linalg.norm(actual[:3,3]-world[:3,3]));rotation=float(np.linalg.norm(Rotation.from_matrix(world[:3,:3].T@actual[:3,:3]@raw_from_optical).as_rotvec()));row=dict(card=cid,tick=t,nominal_position_error_m=position,nominal_orientation_error_rad=rotation,recorded_camera_keys=list(group.keys()));rows.append(row);print(row,flush=True)
    write(SP/'wrist_frame_audit.json',dict(source_sha256=sha(source),rows=rows,scope='offline pose audit only; actual extrinsics never passed to detector or policy'))
if __name__=='__main__':main()
