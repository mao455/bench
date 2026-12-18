"""Small-vector preaction yaw forecast and actual rotation command verification."""
import sys
from types import SimpleNamespace
import h5py
import numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .warm_capture_cutoff import resources,equivalent
from .away_capture_boundary import plan


def recompute(row,layout,directory):
    v=row['predictor_inputs'];robot,routes,checked=resources(directory)
    p=SimpleNamespace(t=row['input_cutoff_tick']+1,layout=layout,last_target=np.array(v['last_issued']),robot=robot,routes=routes,
                      B=v['box_m'],box_seen=v['box_seen_tick'])
    return plan(p,Obs(q=np.array(v['q_measured']),rgb={},instruction=''),np.array(v['sphere_m']),v['hand_goals'],v['remaining_owned_ticks'],checked)


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
    rows=[e for e in ev if e['skill_event']=='choice27_away_prediction']
    if not rows:return dict(card=cid,status='not_reached',predictions=0)
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    bad=[];errs=[]
    for e in rows:
        t=e['input_cutoff_tick'];v=e['predictor_inputs'];computed=recompute(e,layout,CANDIDATES/c['option'])
        future=dict(e,future_objects=[999]*3,future_score=True);again=recompute(future,layout,CANDIDATES/c['option'])
        error=max(float(np.max(abs(q[t]-np.array(v['q_measured'])))),float(np.max(abs(a[t-1]-np.array(v['last_issued'])))))
        errs.append(error)
        if not equivalent(computed,e) or not equivalent(computed,again) or error>1e-8 or not e['before_divergent_action']:
            bad.append(dict(tick=t,reason='forecast_or_cutoff',first_disagreement=next((k for k,v in computed.items() if not equivalent(v,e.get(k))),None),input_error_rad=error))
    commands=[e for e in ev if e['skill_event']=='choice27_away_command'];command_errors=[]
    for e in commands:
        t=e['input_cutoff_tick'];error=max(float(np.max(abs(q[t]-e['q_measured']))),float(np.max(abs(a[t-1]-e['previous_target']))),float(np.max(abs(a[t]-e['target']))))
        command_errors.append(error)
        if error>2e-7 or e['ACT_calls']!=0:bad.append(dict(tick=t,reason='actual_command_or_ACT',error_rad=error))
    result=dict(card=cid,status='verified' if not bad else 'mismatch',predictions=len(rows),selected=sum(e['selected'] is not None for e in rows),
                commands=len(commands),max_input_error_rad=max(errs),max_command_error_rad=max(command_errors,default=None),mismatches=bad,
                source_sha256=sha(run/'policy.log'),scope='Complete nominal finite yaw plan reconstructed from recorded preaction legal q/issued targets/sphere/box hypotheses; future object/score mutation invariant. RGB identity and native box contact are not asserted.')
    write(SP/f'{cid}_away_cutoff.json',result);return result


if __name__=='__main__':
    import json
    for cid in sys.argv[1:]:print(json.dumps(audit(cid),ensure_ascii=False))
