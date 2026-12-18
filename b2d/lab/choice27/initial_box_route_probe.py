"""Offline production route test: two recorded legal box observations, same q."""
import sys
import time
import h5py
import numpy as np
from b2d.control import JointLayout
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from .state import SP, CANDIDATES


def inspect(cid):
    card = read(SP/'cards'/f'{cid}.json'); run = LAB/'runs'/card['run_id']; ep = card['episodes'][0]
    candidate = CANDIDATES/card['option']; sys.path.insert(0,str(candidate))
    from robot import Robot
    from routes import Routes
    ev = events(run,ep)
    plan_event = next(e for e in ev if e['skill_event']=='prospective_route_condition')
    tick = plan_event['tick']
    decision = next(e for e in ev if e['skill_event']=='decision' and e['tick']==tick)
    belief = next(e for e in ev if e['skill_event']=='box_belief_monitor' and e['tick']==tick)
    anchor = next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis')
    anchor_belief = next(e for e in ev if e['skill_event']=='box_belief_monitor' and e['tick']==anchor['tick'])
    layout = JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        q = f['robot/qpos'][tick]
    names = layout.names; arm = list(layout.groups['right_arm']); ai = [names.index(n) for n in arm]
    urdf = PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'
    planner = Routes(Robot(urdf),urdf); prior=read(candidate/'prior.json')
    rows=[]
    for label, box in [('original_frozen_stereo',decision['box']),('same_tick_overhead',belief['current_overhead_proposal'])]:
        start=time.monotonic()
        route,report=planner.plan(dict(zip(names,map(float,q))),arm,layout.lower[ai]+1e-5,layout.upper[ai]-1e-5,
                                  np.array(decision['center']),np.array(box),prior)
        rows.append(dict(observation=label,box_m=box,wall_s=time.monotonic()-start,route_found=route is not None,
                         route=None if route is None else {k:v.tolist() if hasattr(v,'tolist') else v for k,v in route.items() if k!='chain'},
                         report=report))
    result=dict(card=cid,input_cutoff_tick=tick,anchor_tick=anchor['tick'],
                two_observer_disagreement_at_anchor_mm=anchor_belief['proposal_residual_mm'],
                inherited_uncertainty_each_mm=40., disjoint_observer_error_balls=anchor_belief['proposal_residual_mm']>80.,
                rows=rows,source_sha256=sha(run/'policy.log'),
                scope='Only recorded measured q and current RGB-derived estimates used for both production route calls. Alternate observation is not certified truth. No controller changes or physical rescue asserted.')
    write(SP/f'{cid}_initial_box_route_probe.json',result)
    print({k:v for k,v in result.items() if k!='rows'})
    for row in rows:print({k:v for k,v in row.items() if k not in ('route','report')})
    return result


if __name__=='__main__':inspect(sys.argv[1])
