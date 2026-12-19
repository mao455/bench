"""Finite three-finger geometry search with explicit open/closed table envelopes.

This proposes hand geometry, not a controller or a proof of dynamic grasping.
The complete arm route and measured possession still require verification.
"""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

def search(robot,geometry,layout,q,prior):
    names=layout.names;q0=dict(zip(names,map(float,q)));P=robot.pose(q0);initial=np.array(prior['held_center_prior']);radius=float(prior['physical_radius_prior_m']);records=[];accepted=[]
    fingers=[1,2,3];neutral=q0.copy();neutral.update(prior['closed_hand'])
    for name in prior['closed_hand']:
        i=names.index(name);neutral[name]=float(np.clip(neutral[name],layout.lower[i]+.08,layout.upper[i]-.08))
    for finger in [4,5]:
        neutral[f'right_finger{finger}_joint3']=.6;neutral[f'right_finger{finger}_joint4']=.5
    centers=[initial,np.array([.03927182820287145,.033883369757307866,.10036809510135711])]
    # The second center is the already published legal-RGB cavity prior, not a test-object position.
    centers=[c+np.array([dx,dy,dz]) for c in centers for dx,dy,dz in [(0,0,0),(.015,0,0),(-.015,0,0),(0,.015,0),(0,-.015,0),(0,0,.015),(0,0,-.015)]]
    def local_tip(named,finger):return P[:3,:3].T@(robot.pose(named,f'right_finger{finger}_tip_link')[:3,3]-P[:3,3])
    for center_id,C in enumerate(centers):
        thumb_direction=local_tip(neutral,1)-C;thumb_direction/=max(1e-8,np.linalg.norm(thumb_direction));tangent=np.cross(thumb_direction,[0.,0.,1.]);tangent/=max(1e-8,np.linalg.norm(tangent))
        directions={1:thumb_direction,2:-thumb_direction+.25*tangent,3:-thumb_direction-.25*tangent}
        directions={k:v/np.linalg.norm(v) for k,v in directions.items()};postures={};max_error=0.;fits=[]
        for phase,opening in [('closed',0.),('open',.025)]:
            named=neutral.copy()
            for finger in fingers:
                keys=[f'right_finger{finger}_joint{j}' for j in range(1,5)];idx=[names.index(k) for k in keys];lo=layout.lower[idx]+.08;hi=layout.upper[idx]-.08;seed=np.clip([named[k] for k in keys],lo+1e-6,hi-1e-6);goal=C+(radius+.008+opening)*directions[finger]
                def residual(x):
                    trial=named.copy();trial.update(zip(keys,x));return np.r_[local_tip(trial,finger)-goal,.0005*(x-seed)]
                fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=50);error=float(np.linalg.norm(residual(fit.x)[:3]));max_error=max(max_error,error);named.update(zip(keys,fit.x));fits.append(dict(phase=phase,finger=finger,residual_m=error,nfev=int(fit.nfev),status=int(fit.status)))
            postures[phase]=named
        row=dict(center_id=center_id,center_local_m=C.tolist(),fits=fits,max_tip_error_m=max_error,accepted=False)
        if max_error>.008:row['reason']='finite_finger_search_missed';records.append(row);continue
        clouds={};bad=[]
        for phase,named in postures.items():
            poses=geometry.poses(named);points=[]
            for name,(vertices,_) in zip(geometry.names,geometry.meshes):
                if name.startswith(('right_finger','right_palm')):
                    T=poses[name];world=vertices@T[:3,:3].T+T[:3,3];points.append((world-P[:3,3])@P[:3,:3])
            clouds[phase]=np.concatenate(points)-C
            bad.extend(geometry.check(named)['intersections'])
        if bad:row.update(reason='nominal_self_intersection',pairs=bad);records.append(row);continue
        rotations=[]
        original=np.array(prior['orientation'])
        for roll in [-90,-60,-30,0,30,60,90]:
            for pitch in [-90,-60,-30,0,30,60,90]:
                R=Rotation.from_euler('xy',[roll,pitch],degrees=True).as_matrix()@original
                gaps={phase:float(np.min((points@R.T)[:,2])+radius) for phase,points in clouds.items()};margin=min(gaps.values())
                rotations.append(dict(roll_deg=roll,pitch_deg=pitch,clearance_m=margin,gaps=gaps,orientation=R.tolist()))
        best=max(rotations,key=lambda x:x['clearance_m']);row.update(accepted=best['clearance_m']>=.005,reason='nominal_hand_domain' if best['clearance_m']>=.005 else 'table_envelope_not_admitted',best_orientation=best)
        if row['accepted']:
            hand_names=layout.groups['right_hand'];accepted.append(dict(center_local_m=C.tolist(),radius_m=radius,open_hand={k:float(postures['open'][k]) for k in hand_names},closed_hand={k:float(postures['closed'][k]) for k in hand_names},orientation=best['orientation'],nominal_clearance_m=best['clearance_m'],max_tip_error_m=max_error,center_id=center_id))
        records.append(row)
    accepted.sort(key=lambda x:(-x['nominal_clearance_m'],x['max_tip_error_m']))
    return accepted,dict(records=records,solver='finite center proposals and50function-evaluation finger fits; failure is not infeasibility proof',radius_m=radius,tip_surface_offset_m=.008,reference_reserve_rad=.08,minimum_nominal_clearance_m=.005,remaining_unknown=['UR5 route','calibration and ball-position uncertainty','closure swept volume','measured tracking','contact and stable lift','transport and next-stage handoff'])
