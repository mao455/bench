"""Geometric approach alternatives from the current ACT chunk and a support prior.

This is a prospective geometric screen, not an IK/controller implementation.
The intended nominal hand cavity remains fixed while orientation is compared.
"""
import numpy as np
from scipy.spatial.transform import Rotation

BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
BT=np.array([.5,-.43,.75])

def pivot(points,center,rotation):return (np.asarray(points)-center)@np.asarray(rotation).T+center

def alternatives(geometry,layout,chunk,model_names,plane):
    actions=np.asarray(chunk,float).reshape(-1,len(model_names))[:,[list(model_names).index(n) for n in layout.names]]
    actions=np.clip(actions,layout.lower+1e-5,layout.upper-1e-5);corners=np.array([[x,y,z] for x in [0,1] for y in [0,1] for z in [0,1]]);links=[i for i,n in enumerate(geometry.names) if n.startswith('right_finger')]
    clouds=[];centers=[];modes=[]
    for mode in ['raw_bounded','optional_distal_shape']:
        for step,action in enumerate(actions):
            q=dict(zip(layout.names,action))
            if mode=='optional_distal_shape':
                for k in range(2,6):q[f'right_finger{k}_joint3']=.6;q[f'right_finger{k}_joint4']=.5
            poses=geometry.poses(q);points=[]
            for i in links:
                T=poses[geometry.names[i]];local=geometry.bounds[i,0]+corners*(geometry.bounds[i,1]-geometry.bounds[i,0]);points.append(local@T[:3,:3].T+T[:3,3])
            center=.5*(poses['right_finger1_tip_link'][:3,3]+np.mean([poses[f'right_finger{k}_tip_link'][:3,3] for k in range(2,6)],axis=0))
            clouds.append(np.concatenate(points));centers.append(center);modes.append(dict(mode=mode,predicted_step=step))
    clouds=np.array(clouds);centers=np.array(centers)
    def clear(R):
        changed=np.einsum('ij,nkj->nki',R,clouds-centers[:,None,:])+centers[:,None,:];world=changed@BR.T+BT;distance=world[:,:,2]-world[:,:,:2]@np.asarray(plane)[:2]-plane[2];minimum=distance.min(1)
        return float(minimum.min()),int(np.argmin(minimum)),minimum
    original,original_index,minimum=clear(np.eye(3));rows=[]
    for roll in [-60,-30,0,30,60]:
        for pitch in [-60,-30,0,30,60]:
            R=Rotation.from_euler('xy',[roll,pitch],degrees=True).as_matrix();margin,index,_=clear(R);rows.append(dict(roll_deg=roll,pitch_deg=pitch,rotation=R.tolist(),minimum_clearance_m=margin,worst_prediction=modes[index],rotation_norm_rad=float(np.linalg.norm(Rotation.from_matrix(R).as_rotvec()))))
    admitted=[r for r in rows if r['minimum_clearance_m']>=.018]
    selected=min(admitted,key=lambda r:r['rotation_norm_rad']) if admitted else max(rows,key=lambda r:r['minimum_clearance_m'])
    return dict(original_clearance_m=original,original_worst=modes[original_index],geometric_orientation_exists=bool(admitted),selected=selected,candidates=rows,nominal_cavity_invariant=True,required_clearance_m=.018,scope='raw and fully shaped hand endpoints are geometric hypotheses; intermediate shape, IK, actual reference slew, tracking, current object identity and contact remain unverified')
