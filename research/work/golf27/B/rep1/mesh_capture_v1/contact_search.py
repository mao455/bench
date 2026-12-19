"""Finite contact fitting against real fingertip triangles, not tip-origin spheres."""
import itertools
import numpy as np
import trimesh
from scipy.optimize import least_squares


def fit_contacts(robot,geometry,layout,base,prior,radius=.021):
    names=layout['active_joint_names'];lower=dict(zip(names,layout['lower']));upper=dict(zip(names,layout['upper']));keys=[f'right_finger{k}_joint{j}' for k in [1,2] for j in range(1,5)];hand=layout['groups']['right_hand'];P=robot.pose(base);inverse=np.linalg.inv(P)
    meshes={}
    for k in [1,2]:
        index=geometry.names.index(f'right_finger{k}_tip_link');vertices,faces=geometry.meshes[index];meshes[k]=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
    lo=np.array([lower[k]+.08 for k in keys]+[.02,-.04,.07]);hi=np.array([upper[k]-.08 for k in keys]+[.14,.10,.18]);out=[]
    for index,(closure,opposition,distal) in enumerate(itertools.product([.55,.9,1.2],[.05,.35,.65],[.15,.65])):
        base_q=base.copy();base_q.update(prior['closed_hand'])
        for name in hand:base_q[name]=float(np.clip(base_q[name],lower[name]+.08,upper[name]-.08))
        for k in range(1,6):
            base_q[f'right_finger{k}_joint1']=closure if k<=2 else .1
            base_q[f'right_finger{k}_joint3']=distal if k<=2 else .6
            base_q[f'right_finger{k}_joint4']=distal if k<=2 else .6
        base_q['right_finger1_joint2']=opposition
        tips=[(inverse@robot.pose(base_q,f'right_finger{k}_tip_link'))[:3,3] for k in [1,2]];C=np.mean(tips,axis=0);seed=np.clip(np.r_[[base_q[k] for k in keys],C],lo+1e-6,hi-1e-6)
        def unpack(x):
            named=base_q.copy();named.update(zip(keys,x[:8]));return named,x[8:]
        def residual(x):
            named,C=unpack(x);vectors=[];lengths=[]
            for k in [1,2]:
                T=inverse@robot.pose(named,f'right_finger{k}_tip_link');local=T[:3,:3].T@(C-T[:3,3]);near,distance,_=trimesh.proximity.closest_point_naive(meshes[k],local[None,:]);vector=T[:3,:3]@(near[0]-local);d=float(distance[0]);vectors.append(vector/max(1e-9,d));lengths.append(d)
            return np.r_[np.array(lengths)-radius-.0002,.02*(vectors[0]+vectors[1]),.00015*(x-seed)]
        fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=120,ftol=1e-7,xtol=1e-7,gtol=1e-7);named,C=unpack(fit.x);err=residual(fit.x)
        out.append(dict(index=index,seed=[closure,opposition,distal],named=named,center_local_m=C.tolist(),radius_m=radius,contact_gap_error_m=float(np.max(abs(err[:2]))),opposition_error=float(np.linalg.norm(err[2:5])/.02),nfev=int(fit.nfev)))
    return out
