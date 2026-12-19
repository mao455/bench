"""Physical pinhole constraints on an empirically fitted table homography."""
import numpy as np

def assess(H,plane_z,focal,nominal_origin):
    K=np.array([[focal,0,320.],[0,focal,240.],[0,0,1.]])
    try:M=np.linalg.solve(K,np.linalg.inv(np.asarray(H,float)))
    except np.linalg.LinAlgError:return dict(available=False,reasons=['singular_plane_map'])
    a,b=M[:,0],M[:,1];na,nb=np.linalg.norm(a),np.linalg.norm(b)
    if min(na,nb)<1e-8:return dict(available=False,reasons=['degenerate_plane_map'])
    scale=2/(na+nb)
    if M[2,2]<0:scale=-scale
    r1=a*scale;r2=b*scale;r3=np.cross(r1,r2);R=np.stack([r1,r2,r3],axis=1);U,_,V=np.linalg.svd(R);R=U@V
    t=M[:,2]*scale;origin=-R.T@t;origin[2]+=plane_z
    orthogonality=abs(float(a@b/(na*nb)));anisotropy=abs(float(na/nb-1));tilt=float(np.degrees(np.arccos(np.clip(-R[2,2],-1,1))));delta=origin-np.asarray(nominal_origin)
    reasons=[]
    if orthogonality>.10 or anisotropy>.10:reasons.append('not_a_consistent_metric_pinhole_map')
    if tilt>15.:reasons.append('overhead_orientation_outside_declared_domain')
    if np.linalg.norm(delta[:2])>.10 or abs(delta[2])>.15:reasons.append('camera_origin_outside_declared_domain')
    return dict(available=not reasons,reasons=reasons,estimated_origin_m=origin.tolist(),nominal_origin_m=list(nominal_origin),tilt_deg=tilt,orthogonality=orthogonality,scale_anisotropy=anisotropy,
                domain=dict(horizontal_origin_radius_m=.10,vertical_origin_halfwidth_m=.15,tilt_deg=15.,metric_residual=.10),scope='broad explicit nominal-camera prior domain, not a calibrated confidence bound')
