"""Independent post-run Q1 labels, no policy import and no information return."""
from b2d.lab.core import *
from .geometry import Robot,hand_bounds,clearances
import numpy as np,h5py,sys
from scipy.spatial.transform import Rotation

def score_arrays(good,inside,release,withdraw,other_starts,H=360):
    good=np.asarray(good,dtype=bool);n=len(good)
    windows=[s for s in range(max(0,n-9)) if bool(np.all(good[s:s+10]))]
    first=windows[0] if windows else None
    out=dict(G360=first is not None and first+9<360,Q1='not_evaluated',H=H,n=n,first_stable_start=first)
    if n<H+40:return dict(out,reason='short/censored prefix; Q1 not evaluated')
    if first is None or first+9>=H:return dict(out,Q1='fail',reason='no stable first ball by H')
    if any(s is not None and s<first for s in other_starts):return dict(out,Q1='fail',reason='wrong order')
    if first in other_starts:return dict(out,Q1='unknown',reason='simultaneous first stable')
    if inside is None or release is None or withdraw is None:return dict(out,Q1='unknown',reason='release/withdrawal/retention evidence missing')
    if not all(inside[H:H+40]) or not all(good[H+30:H+40]):return dict(out,Q1='fail',reason='extended retention failed')
    qualified=[s for s in windows if s+9<H and all(release[s:s+10])]
    if not qualified:return dict(out,Q1='unknown',reason='cannot establish support-free ten-point stable window')
    w=next((i for i in range(qualified[0],H) if all(withdraw[i:min(i+10,n)])),None)
    if w is None:return dict(out,Q1='unknown',reason='measured withdrawal not established by H')
    if not all(release[H:H+40]):return dict(out,Q1='unknown',reason='possible hand support during retention')
    return dict(out,Q1='pass',reason='ordered stable, conservative geometry release/withdrawal and extended retention',released_stable_start=qualified[0],withdraw_tick=w,withdraw_seconds=w/20)

def audit(recording,layout,H=360):
    up=PROJECT/'data/Bench2Dex';sys.path.insert(0,str(up));from success import condition_evaluator as ce,state_utils as su
    cfg=yaml.safe_load((up/'scenes/27_ball_box_loading.yaml').read_text());urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);bounds=hand_bounds(urdf)
    names=read(layout)['active_joint_names'];R=np.array([[0,-1,0],[1,0,0],[0,0,1]]);translation=np.array([.5,-.43,.75]);goodall=[];inall=[];centers=None
    with h5py.File(recording) as f:
        n=int(f['meta/frame_count'][()]);n=min(n,H+40);qs=f['robot/qpos'][:n]
        for stage in cfg['metrics']['stages']:
            cond=stage['success_condition'];zone=next(x for x in cond['conditions'] if x['type']=='object_in_container_zone');obj=zone['object'];box=zone['container'];op=f['objects/'+obj+'/pose_world'][:n];bp=f['objects/'+box+'/pose_world'][:n];vel=f['objects/'+obj+'/lin_vel_world'][:n];good=[];inside=[];C=[]
            for a,b,v in zip(op,bp,vel):
                if not np.isfinite(np.r_[a,b,v]).all() or abs(np.linalg.norm(a[3:])-1)>.005:raise ValueError('Invalid recorded xyzw')
                state={obj:dict(pose_world=a,lin_vel_world=v),box:dict(pose_world=b)}
                good.append(bool(ce.evaluate_condition_tree(cond,state,{'dt':.05})));inside.append(bool(ce.evaluate_condition_tree(zone,state,{'dt':.05})));C.append(R.T@(su.quat_rotate_vector(a,zone['object_center_offset'])-translation))
            goodall.append(good);inall.append(inside)
            if centers is None:centers=C
        cl=[];release=[];withdraw=[]
        for q,C in zip(qs,centers):
            d=dict(zip(names,map(float,q)));c=clearances(robot,bounds,d,C);cl.append(c)
            release.append(c['right']>0 and c['left']>0)
            withdraw.append(c['right']>.04 and np.linalg.norm(robot.pose(d)[:3,3]-C)>.15)
    other=[next((s for s in range(len(g)-9) if all(g[s:s+10])),None) for g in goodall[1:]]
    result=score_arrays(goodall[0],inall[0],release,withdraw,other,H)
    result.update(source='independent recorded truth + measured q/FK; no contacts; nominal collision-mesh AABB proxy',radius_upper_mm=55,geometry_error_mm=15,withdraw_clearance_mm=40,withdraw_palm_distance_mm=150,all_hand_links=len(bounds),recording_sha256=sha(recording),clearance_mm=[{k:v*1000 for k,v in c.items()} for c in cl],times='pre-action zero-based20Hz; xyzw recorded; base Rz90+[.5,-.43,.75]m')
    return result

def main():
    run=Path(sys.argv[1]);m=read(run/'manifest.json');out=[]
    for ep in range(m['plan']['start'],m['plan']['start']+m['plan']['episodes']):
        rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));r=audit(rec,run/f'audit/layout_episode_{ep:06d}.json');r['episode']=ep;out.append(r)
    write(run/'audit/q1.json',out);print(json.dumps([{k:v for k,v in r.items() if k!='clearance_mm'} for r in out],ensure_ascii=False))
if __name__=='__main__':main()
