"""Production preshape helper under fixed legal ACT intent and ideal joint following."""
import sys,os,contextlib
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.control import JointLayout,Obs
from .state import SP,CANDIDATES

def main(cid,method="cavity_preshape_v9"):
    sys.path.insert(0,str(CANDIDATES/method));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex')
    from controller import Policy
    from preshape import Preshape,cavity
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=layout.names
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q0=f['robot/qpos'][400];raw=f['action/commanded'][400].astype(float);last=f['action/commanded'][399].astype(float)
    arm=[names.index(n) for group in ['right_arm','left_arm'] for n in layout.groups[group]];right=[names.index(n) for n in layout.groups['right_arm']]
    trajectories={}
    for mode in ['slewed_parent_reference','absolute_ACT_reference']:
        p=Policy(layout);shape=Preshape();p.last_target=last.copy();q=q0.copy();rows=[]
        with (SP/f'{method}_{cid}_{mode}_synthetic.log').open('w') as sink:
            for i in range(80):
                p.t=401+i;limits=np.full(len(names),.08);limits[arm]=.04
                nominal=p.last_target+np.clip(raw-p.last_target,-limits,limits)
                if mode=='absolute_ACT_reference':nominal[right]=raw[right]
                with contextlib.redirect_stdout(sink):target=shape.step(p,Obs(q=q,rgb={},instruction=''),nominal,raw)
                P=p.robot.pose(dict(zip(names,map(float,target))));rows.append(dict(tick=400+i,palm_m=P[:3,3].tolist(),cavity_m=cavity(p.routes.geometry,names,target).tolist(),max_step_rad=float(np.max(abs(target-p.last_target)))))
                p.last_target=target.copy();q=target.copy()
        trajectories[mode]=rows
    g=p.routes.geometry;desired=cavity(g,names,raw);summary={mode:dict(final_cavity_error_mm=float(np.linalg.norm(np.array(rows[-1]['cavity_m'])-desired)*1000),last10_cavity_motion_mm=float(np.linalg.norm(np.array(rows[-1]['cavity_m'])-np.array(rows[-11]['cavity_m']))*1000),final_palm_m=rows[-1]['palm_m']) for mode,rows in trajectories.items()}
    write(SP/f'{cid if method=="cavity_preshape_v9" else method+"_"+cid}_cavity_reference_probe.json',dict(summary=summary,trajectories=trajectories,desired_cavity_m=desired.tolist(),scope='Numerical counterexample only: initial legal recorded q/issued target, fixed ACT intent, ideal q=last issued. No PhysX or actual child-feedback claim. Same production helper; counterfactual uses absolute raw ACT arm pose for reference instead of already-slewed parent arm.'))
    print(cid,summary)

if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
