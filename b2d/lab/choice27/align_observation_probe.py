"""Offline distinguish live goal jitter, tracking and stale model holds in alignment."""
import sys
import h5py
import numpy as np
from b2d.lab.core import LAB, read, write, sha, PROJECT
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP


def probe(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];g=Geometry()
    source=next((run/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:q=f['robot/qpos'][:];targets=f['action/commanded'][:]
    commands=[e for e in ev if e['skill_event']=='choice27_independent_command' and e['phase']=='align']
    rows=[];previous_goal=None
    for e in commands:
        t=e['tick'];goal=np.array(e['goal_m']);P=g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'];last=g.poses(dict(zip(names,map(float,targets[t-1]))))['right_palm_link'];actual=g.poses(dict(zip(names,map(float,targets[t]))))['right_palm_link']
        rows.append(dict(tick=t,model_age_ticks=e['observation_age_ticks'],fresh=e['observation_age_ticks']<=10,measured_goal_error_mm=float(np.linalg.norm(P[:3,3]-goal)*1000),previous_issued_goal_error_mm=float(np.linalg.norm(last[:3,3]-goal)*1000),new_issued_goal_error_mm=float(np.linalg.norm(actual[:3,3]-goal)*1000),palm_following_error_mm=float(np.linalg.norm(last[:3,3]-P[:3,3])*1000),goal_jump_mm=None if previous_goal is None else float(np.linalg.norm(goal-previous_goal)*1000),sphere_m=e['sphere_m'],palm_m=P[:3,3].tolist(),goal_m=goal.tolist(),command_step_rad=float(np.max(abs(targets[t]-targets[t-1]))),command_palm_step_mm=float(np.linalg.norm(actual[:3,3]-last[:3,3])*1000)))
        previous_goal=goal
    report=dict(card=cid,rows=rows,align_ticks=len(rows),fresh_ticks=sum(r['fresh'] for r in rows),inside10mm=sum(r['measured_goal_error_mm']<10 for r in rows),inside10mm_and_fresh=sum(r['measured_goal_error_mm']<10 and r['fresh'] for r in rows),max_goal_jump_mm=max((r['goal_jump_mm'] or 0 for r in rows),default=None),exit=[e for e in ev if e['skill_event']=='choice27_capture_exit'],scope='Recorded legal goals and actual named encoder/target FK.10mm/10ticks are original align predicates. Current-cycle goal may already be updated; no truth used.',source_sha256=sha(source))
    write(SP/f'{cid}_align_observation_probe.json',report)
    print({k:v for k,v in report.items() if k not in ('rows','exit')})
    print('sample',rows[::10]);print('last',rows[-1:])
    return report


if __name__=='__main__':
    for cid in sys.argv[1:]:probe(cid)
