"""Nominal grasp/support feasibility from legal priors and named robot geometry."""
import sys,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main():
    root=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(root));from robot import Robot
    geometry=Geometry();robot=Robot(URDF);card=read(SP/'cards/G021.json');run=LAB/'runs'/card['run_id'];spec=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');names=spec['active_joint_names'];layer=lines(run/'audit/attempt27_layers.jsonl')[0];base=dict(zip(names,layer['q']));lower=dict(zip(names,spec['lower']));upper=dict(zip(names,spec['upper']))
    source=PROJECT/'research/work/reach27/B/rep1/golf_goalset_v6/golf_prior.json';prior=read(source);C=np.array(prior['held_center_prior']);R=np.array(prior['orientation']);radius=prior['physical_radius_prior_m'];rows=[]
    for style in ['historical_raw','interior_reference','interior_distal_fold']:
        for phase in ['open_hand','closed_hand']:
            q=base.copy();q.update(prior[phase])
            if style!='historical_raw':
                for name in prior[phase]:q[name]=float(np.clip(q[name],lower[name]+.08,upper[name]-.08))
            if style=='interior_distal_fold':
                for finger in range(2,6):
                    q[f'right_finger{finger}_joint3']=.6;q[f'right_finger{finger}_joint4']=.5
            poses=geometry.poses(q);P=poses['right_palm_link'];points=[]
            for name,(vertices,_) in zip(geometry.names,geometry.meshes):
                if name.startswith(('right_finger','right_palm')):
                    T=poses[name];world=vertices@T[:3,:3].T+T[:3,3];points.append((world-P[:3,3])@P[:3,:3])
            local=np.concatenate(points);tips=np.array([(poses[f'right_finger{k}_tip_link'][:3,3]-P[:3,3])@P[:3,:3] for k in range(1,6)])
            candidates=[]
            for roll in [-60,-30,0,30,60]:
                for pitch in [-60,-30,0,30,60]:
                    orientation=Rotation.from_euler('xy',[roll,pitch],degrees=True).as_matrix()@R
                    clearance=float(np.min(((local-C)@orientation.T)[:,2])+radius)
                    candidates.append(dict(roll_deg=roll,pitch_deg=pitch,minimum_hand_table_clearance_m=clearance,orientation=orientation.tolist()))
            best=max(candidates,key=lambda c:c['minimum_hand_table_clearance_m']);nominal=next(c for c in candidates if c['roll_deg']==0 and c['pitch_deg']==0)
            row=dict(style=style,phase=phase,reference_violation_rad=max(max(lower[n]-v,v-upper[n],0) for n,v in q.items()),nominal=nominal,best=best,tip_surface_radial_errors_m=(np.linalg.norm(tips-C,axis=1)-radius-.008).tolist(),candidates=candidates)
            rows.append(row);print(style,phase,'min_mm',round(nominal['minimum_hand_table_clearance_m']*1000,1),'best_mm',round(best['minimum_hand_table_clearance_m']*1000,1),'rotation',best['roll_deg'],best['pitch_deg'],'tip_errors_mm',np.round(np.array(row['tip_surface_radial_errors_m'])*1000,1).tolist(),flush=True)
    write(SP/'grasp_envelope_probe.json',dict(rows=rows,prior_sha256=sha(source),geometry_urdf_sha256=sha(URDF),simulation_calls=0,truth_used=False,scope='nominal geometry screen only; current observed target, IK, arm transport, uncertainty, tracking and contact dynamics remain untested; finite orientation search is not an impossibility proof'))

if __name__=='__main__':main()
