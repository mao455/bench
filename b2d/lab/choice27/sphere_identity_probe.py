"""Test an RGB shape/known-robot exclusion hypothesis on archived legal inputs."""
import sys,io
import cv2,h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry
from .state import SP
from .sphere_appearance_probe import proposals


def robot_mask(g,poses,shape):
    F=640*15/20.955;R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);mask=np.zeros(shape[:2],np.uint8)
    for name,(vertices,_) in zip(g.names,g.meshes):
        p=poses[name];world=(vertices@p[:3,:3].T+p[:3,3])@R.T+T;depth=1.8-world[:,2]
        if np.any(depth<.05):continue
        uv=np.c_[320+F*world[:,0]/depth,240-F*world[:,1]/depth]
        cv2.fillConvexPoly(mask,cv2.convexHull(np.round(uv).astype(np.int32)),255)
    return cv2.dilate(mask,np.ones((5,5),np.uint8))


def main(cid):
    candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31';sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'))
    import golf_plane
    from golf_vision import circles
    from vision import F,BASE_R,BASE_T
    from success.state_utils import quat_rotate_vector
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
    g=Geometry();prior=np.array(read(candidate/'capture_prior.json')['held_center_local_m']);a=golf_plane.PlaneGolf();b=golf_plane.PlaneGolf();rows=[]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in range(350,456,5):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right']}
            poses=g.poses(dict(zip(names,map(float,f['robot/qpos'][tick]))));p=poses['right_palm_link'];anchor=p[:3,:3]@prior+p[:3,3]
            mask=robot_mask(g,poses,rgb['cam_overhead'].shape);raw=proposals(rgb['cam_overhead']);kept=[]
            for d in raw:
                u,v,r=d['pixel']
                if d['score']<.55 or mask[round(v),round(u)]:continue
                if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<4 for x in kept):continue
                kept.append((d['pixel'],np.array([0,0,-1]),float(np.arctan(r/F)),d['score']))
            golf_plane.circles=circles;old=a.update(tick,rgb,anchor)
            golf_plane.circles=lambda image:kept;new=b.update(tick,rgb,anchor);golf_plane.circles=circles
            truth=BASE_R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-BASE_T)
            def pack(d):return None if d is None else dict(center_m=d['center'].tolist(),error_mm=float(np.linalg.norm(d['center']-truth)*1000),pixel=d['pixel'],age_ticks=d['age_ticks'])
            rows.append(dict(tick=tick,old=pack(old),new=pack(new),raw=len(raw),kept=[x[0] for x in kept]))
    summary={k:dict(available=sum(r[k] is not None for r in rows),errors_mm=[round(r[k]['error_mm'],1) for r in rows if r[k] is not None]) for k in ['old','new']}
    write(SP/f'{cid}_sphere_identity_probe.json',dict(rows=rows,summary=summary,scope='Diagnostic only. Fixed .55 dimensionless radial/texture score, nominal robot silhouette excluded, original support/size/history/anchor rules. Labels computed after predictions. No controller promotion.'))
    print(cid,summary,flush=True)


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
