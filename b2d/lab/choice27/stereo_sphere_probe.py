"""Offline alternative: supported sphere fits to RGB-derived stereo protrusions."""
import io,sys
import cv2,h5py,numpy as np
from PIL import Image
from scipy.optimize import least_squares
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main(cid):
    candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31'
    sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'))
    from stereo_surface import StereoSurface
    from golf_memory import SphereMemory
    from vision import base,BASE_R,BASE_T
    from success.state_utils import quat_rotate_vector
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];g=Geometry()
    prior=np.asarray(read(candidate/'capture_prior.json')['held_center_local_m']);surface=StereoSurface();memory=SphereMemory();rows=[]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in range(370,455,5):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']}
            surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);candidates=[]
            if surface.last_surface is not None:
                world,valid,height,hsv,plane=surface.last_surface
                raised=valid&(height>.007)&(height<.060)&(hsv[:,:,1]<100)&(hsv[:,:,2]>75)
                mask=cv2.morphologyEx(np.uint8(raised)*255,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
                count,labels,stats,centroids=cv2.connectedComponentsWithStats(mask)
                for label in range(1,count):
                    area=stats[label,cv2.CC_STAT_AREA]
                    if not 8<=area<=700:continue
                    pts=world[(labels==label)&raised]
                    if len(pts)<8:continue
                    extent=np.ptp(pts,axis=0)
                    if max(extent[:2])>.08 or max(extent[:2])<.010:continue
                    seed=np.median(pts[:,:2],axis=0)
                    def center(x):return np.r_[x,np.dot(plane[:2],x)+plane[2]+.021]
                    def residual(x):return np.linalg.norm(pts-center(x),axis=1)-.021
                    fit=least_squares(residual,seed,bounds=(seed-.03,seed+.03),loss='soft_l1',f_scale=.004,max_nfev=30)
                    error=abs(residual(fit.x))
                    if np.median(error)>.006 or np.quantile(error,.9)>.015:continue
                    C=base(center(fit.x));u,v=centroids[label]
                    candidates.append(dict(center=C.tolist(),pixel=[float(u),float(v),float(np.sqrt(area/np.pi))],radius_m=.021,fill=1.,fit_median_m=float(np.median(error)),points=len(pts)))
            P=g.poses(dict(zip(names,map(float,f['robot/qpos'][tick]))))['right_palm_link'];anchor=P[:3,:3]@prior+P[:3,3]
            chosen=memory.update(tick,candidates,anchor)
            truth=BASE_R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-BASE_T)
            rows.append(dict(tick=tick,candidates=len(candidates),nearest_candidate_error_mm=min((float(np.linalg.norm(np.asarray(x['center'])-truth)*1000) for x in candidates),default=None),selected=None if chosen is None else dict(center_m=chosen['center'].tolist(),error_mm=float(np.linalg.norm(chosen['center']-truth)*1000),age_ticks=chosen['age_ticks'])))
    selected=[r['selected'] for r in rows if r['selected']]
    summary=dict(frames=len(rows),available=len(selected),errors_mm=[round(d['error_mm'],2) for d in selected],frames_with_candidate_within15mm=sum(r['nearest_candidate_error_mm'] is not None and r['nearest_candidate_error_mm']<=15 for r in rows))
    write(SP/f'{cid}_stereo_sphere_probe.json',dict(summary=summary,rows=rows,scope='Diagnostic only. Fit uses RGB stereo and known radius/support model; truth appended after prediction. No online promotion.'))
    print(cid,summary,flush=True)

if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
