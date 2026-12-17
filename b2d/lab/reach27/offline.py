"""Read-only legacy counterfactuals; never count geometric alternatives as real rescues."""
import sys,json,time
from pathlib import Path
import numpy as np,h5py
from b2d.lab.core import *
from .geometry import Geometry,events

def plan():
    candidate=PROJECT/'research/work/reach27/B/rep1/route_v1';sys.path.insert(0,str(candidate))
    from routes import Routes
    from robot import Robot
    from .geometry import URDF
    routes=Routes(Robot(URDF),URDF);prior=read(candidate/'prior.json');out=[]
    for rid,ep in [('20261217_215311_e04bea2e',1702),('20261217_214038_bf02dcd2',1683)]:
        run=LAB/'runs'/rid;ev=events(run,ep);event=next(x for x in ev if x['skill_event']=='approach_away_from_container');tick=event['tick'];rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));l=read(run/f'audit/layout_episode_{ep:06d}.json');names=l['active_joint_names'];arm=l['groups']['right_arm'];idx=[names.index(n) for n in arm]
        with h5py.File(rec) as f:q=dict(zip(names,map(float,f['robot/qpos'][tick])))
        # C and B originate in policy events from RGB, not recorded object truth.
        for allow in (False,True):
            result,evidence=routes.plan(q,arm,np.array(l['lower'])[idx]+1e-5,np.array(l['upper'])[idx]-1e-5,np.array(event['sphere']),np.array(event['box']),prior,allow_yaw=allow,seconds=50)
            row=dict(run=rid,episode=ep,tick=tick,allow_yaw=allow,evidence=evidence,result=None if result is None else {k:np.asarray(v).tolist() if isinstance(v,(np.ndarray,list)) else v for k,v in result.items()},type='offline_counterfactual_not_execution')
            out.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
    write(LAB/'studies/reach27/offline_routes_v1.json',out)

if __name__=='__main__':plan()
