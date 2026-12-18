"""Offline test of nominal robot silhouette exclusion for small-circle identity."""
import io, sys
import cv2, h5py, numpy as np
from PIL import Image
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP
from .small_circle_probe import small_circles

def main(cid):
    candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31'
    sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'))
    import golf_plane
    from golf_vision import circles
    from vision import F,BASE_R,BASE_T
    from success.state_utils import quat_rotate_vector
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];g=Geometry()
    prior=np.array(read(candidate/'capture_prior.json')['held_center_local_m'])
    original=golf_plane.PlaneGolf();masked=golf_plane.PlaneGolf();rows=[]
    path=next((run/'recordings').rglob('*.hdf5'))
    with h5py.File(path) as f:
        for tick in range(370,455,5):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right']}
            q=dict(zip(names,map(float,f['robot/qpos'][tick])));poses=g.poses(q);P=poses['right_palm_link'];anchor=P[:3,:3]@prior+P[:3,3]
            mask=np.zeros((480,640),np.uint8)
            for name,(vertices,faces) in zip(g.names,g.meshes):
                T=poses[name];points=(vertices@T[:3,:3].T+T[:3,3])@BASE_R.T+BASE_T
                depth=1.8-points[:,2]
                if np.any(depth<.05):continue
                uv=np.c_[320+F*points[:,0]/depth,240-F*points[:,1]/depth]
                # Per-link convex hull conservatively excludes the known robot silhouette.
                hull=cv2.convexHull(np.round(uv).astype(np.int32));cv2.fillConvexPoly(mask,hull,255)
            mask=cv2.dilate(mask,np.ones((7,7),np.uint8))
            cs=small_circles(rgb['cam_overhead'],circles)
            keep=[];excluded=[]
            for item in cs:
                u,v,r=item[0]
                if not (0<=u<640 and 0<=v<480):continue
                (excluded if mask[int(v),int(u)] else keep).append(item)
            golf_plane.circles=circles;a=original.update(tick,rgb,anchor)
            golf_plane.circles=lambda image:keep;b=masked.update(tick,rgb,anchor)
            golf_plane.circles=circles
            # Independent labels are computed only after both legal-observation predictions.
            truth=BASE_R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-BASE_T)
            W=BASE_R@truth+BASE_T;uv=np.array([320+F*W[0]/(1.8-W[2]),240-F*W[1]/(1.8-W[2])])
            def pack(d):return None if d is None else dict(center_m=np.asarray(d['center']).tolist(),error_mm=float(np.linalg.norm(d['center']-truth)*1000),pixel=d['pixel'],age_ticks=d['age_ticks'])
            rows.append(dict(tick=tick,original=pack(a),masked=pack(b),raw_candidates=len(cs),kept_candidates=len(keep),truth_inside_nominal_robot_mask=bool(mask[int(np.clip(uv[1],0,479)),int(np.clip(uv[0],0,639))]),closest_kept_pixel_error=float(min((np.linalg.norm(np.array(x[0][:2])-uv) for x in keep),default=float('inf')))))
            if tick==430:
                im=rgb['cam_overhead'].copy();im[mask>0]=(im[mask>0]*.5).astype(np.uint8)
                for x in keep:
                    u,v,r=x[0];cv2.circle(im,(round(u),round(v)),round(r),(0,170,100),1)
                Image.fromarray(im).save(SP/f'{cid}_geometry_mask_probe.jpg')
    summary={}
    for key in ['original','masked']:
        ds=[r[key] for r in rows if r[key] is not None]
        summary[key]=dict(frames=len(rows),available=len(ds),errors_mm=[round(d['error_mm'],2) for d in ds])
    summary['truth_excluded_frames']=sum(r['truth_inside_nominal_robot_mask'] for r in rows)
    write(SP/f'{cid}_geometry_mask_probe.json',dict(summary=summary,rows=rows,source_sha256=sha(path),scope='Offline diagnostic only. Model silhouette from legal q/URDF and nominal calibration. No controller promotion. Labels appended after predictions.'))
    print(cid,summary,flush=True)

if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
