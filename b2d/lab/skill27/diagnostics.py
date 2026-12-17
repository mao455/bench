"""Offline first-physical-event summaries; never imported by the actor."""
import json,sys
from pathlib import Path
import numpy as np,h5py,yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write
from .report import events,split_events
from .geometry import Robot
R=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
T=np.array([.5,-.43,.75])

def sphere_centers(pose,offset):
    pose=np.asarray(pose)
    return (pose[:,:3]+Rotation.from_quat(pose[:,3:]).apply(offset)-T)@R

def capture_window(transitions,n):
    close=next((e['tick'] for e in transitions if e.get('next_mode')=='close'),None)
    if close is None:return None,None
    end=next((e['tick'] for e in transitions if e.get('next_mode')=='retry_open' and e['tick']>close),n)
    return close,min(end,n)

def analyze(run):
    run=Path(run);m=read(run/'manifest.json');groups=split_events(events(run));out=[]
    cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text())
    cond=cfg['metrics']['stages'][0]['success_condition']['conditions']
    zone=next(x for x in cond if x['type']=='object_in_container_zone')
    robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
    grades={e['episode']:e for e in read(run/'audit/q1.json')} if (run/'audit/q1.json').exists() else {}
    for ep,ev in zip(range(m['plan']['start'],m['plan']['start']+m['plan']['episodes']),groups):
        de={e['tick']:e for e in ev if e['skill_event']=='decision'}
        tr=[e for e in ev if e['skill_event']=='transition']
        names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
        rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
        with h5py.File(rec) as h:
            q=h['robot/qpos'][:];cmd=h['action/commanded'][:]
            C=sphere_centers(h['objects/'+zone['object']+'/pose_world'][:],zone['object_center_offset'])
        P=np.array([robot.pose(dict(zip(names,x)))[:3,3] for x in q])
        est=np.array([de.get(i,{}).get('center') or [np.nan]*3 for i in range(len(q))])
        shift=np.linalg.norm(C[:,:2]-C[0,:2],axis=1);lift=C[:,2]-C[0,2]
        close=next((e['tick'] for e in tr if e['next_mode']=='close'),None)
        descent=next((e['tick'] for e in tr if e['next_mode']=='descend'),None)
        retry=next((e['tick'] for e in tr if e['next_mode']=='retry_open'),len(q))
        raised=next((e['tick'] for e in tr if e['next_mode']=='raise'),None)
        r=dict(run=run.name,episode=ep,Q1=grades.get(ep,{}).get('Q1','unknown'),G360=grades.get(ep,{}).get('G360'),first_close_tick=close,first_descent_tick=descent,first_raise_tick=raised,first_retry_tick=retry if retry<len(q) else None,peak_lift_mm=float(lift.max()*1000),first_lift25_tick=next((i for i,x in enumerate(lift) if x>.025),None),first_shift10_tick=next((i for i,x in enumerate(shift) if x>.01),None),retries=sum(e['next_mode']=='retry_open' for e in tr),loss_events=sum(e['skill_event']=='observed_carry_loss' for e in ev),transitions=[dict(tick=e['tick'],seconds=e['tick']/20,old=e['mode'],new=e['next_mode']) for e in tr])
        if close is not None:
            _,end=capture_window(tr,len(q));r['preclosure_retries']=sum(e['next_mode']=='retry_open' and e['tick']<close for e in tr);r.update(close_visual_error_mm=((est[close]-C[close])*1000).tolist(),preclose_shift_mm=float(shift[close]*1000),closure_shift_mm=float(np.linalg.norm(C[min(close+24,end-1),:2]-C[close,:2])*1000),first_attempt_peak_lift_mm=float(lift[close:end].max()*1000))
        if descent is not None and close is not None and close>descent:
            r['descent_peak_palm_mm_per_tick']=float(np.linalg.norm(np.diff(P[descent:close+1],axis=0),axis=1).max()*1000)
        out.append(r)
    result=dict(source='Independent post-run original HDF5; rotated locked object center offset; measured q/nominal FK; never policy input',run=run.name,episodes=out)
    write(LAB/'studies/skill27'/f'{run.name}_first_events.json',result);return result
if __name__=='__main__':
    for arg in sys.argv[1:]:
        r=analyze(LAB/'runs'/arg)
        print(json.dumps(dict(r,episodes=[{k:v for k,v in e.items() if k!='transitions'} for e in r['episodes']]),ensure_ascii=False))
