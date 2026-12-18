"""Offline current wrist source at real rotation failure; native labels appended last."""
import io,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES
from .post_view_wrist import robot_region_clear,serial


def probe(cid):
    c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory));from robot import Robot
    from golf_vision import circles
    from golf_memory import SphereMemory
    ev=events(root,c['episodes'][0]);commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'};arrived=next(e['tick'] for e in ev if e['skill_event']=='choice27_away_arrived');start=next(e['tick'] for e in ev if e['skill_event']=='choice27_away_trigger');names=read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');g=Geometry();cal=read(directory/'calibration.json');hist=SphereMemory();source=next((root/'recordings').rglob('*.hdf5'));rows=[]
    with h5py.File(source) as f:
        for t in range(start,arrived+1):
            e=commands.get(t,commands[t-1]);prior=np.asarray(e['sphere_m']);surface=e['support_z_m'];q=dict(zip(names,map(float,f['robot/qpos'][t])));poses=g.poses(q);candidates=[];kept=[]
            for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
                rgb=np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/cam_wrist_{side}/rgb'][t],np.uint8).tobytes())).convert('RGB'));cc=cal[side];T=robot.pose(q,link)@np.asarray(cc['mount'])
                for pixel,ray,alpha,fill in circles(rgb,np.asarray(cc['K']),np.asarray(cc['dist'])):
                    if not .015<alpha<.9:continue
                    C=T[:3,3]+T[:3,:3]@ray*.021/np.sin(alpha)
                    if not -.1<C[2]<.65 or np.linalg.norm(C)>1.1:continue
                    gap=float(np.linalg.norm(C-prior));supportgap=abs(C[2]-surface-.021);clear,block=robot_region_clear(g,poses,C);eligible=gap<=.035 and supportgap<=.035 and clear
                    d=dict(center=C.tolist(),side=side,pixel=pixel,prior_gap_mm=gap*1000,support_gap_mm=supportgap*1000,robot_region_clear=clear,blocking_link=block,eligible=eligible);candidates.append(d)
                    if eligible:kept.append(dict(center=C.tolist(),pixel=pixel,radius_m=.021,view=side))
            selected=serial(hist.update(t,kept,prior));rows.append(dict(tick=t,prior_m=prior.tolist(),prior_age_ticks=e['observation_age_ticks'],support_m=surface,candidates=candidates,selected=selected))
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
    R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
    with h5py.File(source) as f:
        for row in rows:
            C=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][row['tick']],[-.0065395,-.0304375,.0209435])-T);row['native_center_m']=C.tolist();row['prior_error_mm']=float(np.linalg.norm(np.asarray(row['prior_m'])-C)*1000)
            for d in row['candidates']:d['offline_error_mm']=float(np.linalg.norm(np.asarray(d['center'])-C)*1000)
            row['selected_error_mm']=None if row['selected'] is None else float(np.linalg.norm(np.asarray(row['selected']['center'])-C)*1000)
    out=dict(card=cid,start=start,arrived=arrived,rows=rows,source_sha256=sha(source),scope='Current recorded RGB and q; all proposals/eligibility/history computed before native labels. JPEG wrist fidelity limitation. Stops at actual parent handoff, no counterfactual postfork frames.')
    write(SP/f'{cid}_rotation_wrist_probe.json',out)
    for row in rows:
        if row['tick']%10==0 or row['tick']>=arrived-3:print(cid,row['tick'],'prior_mm',round(row['prior_error_mm'],3),'selected_mm',row['selected_error_mm'],'candidates',[(x['side'],round(x['prior_gap_mm'],2),round(x['support_gap_mm'],2),x['robot_region_clear'],round(x['offline_error_mm'],2)) for x in row['candidates']],flush=True)

if __name__=='__main__':probe(sys.argv[1])
