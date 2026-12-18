"""Recompute original and boundary-rescue yaw decisions from their legal cutoff."""
import sys
from types import SimpleNamespace
import numpy as np,h5py
from b2d.control import JointLayout,Obs
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .warm_capture_cutoff import resources
from .identity_cutoff import equivalent
from .away_capture_cutoff import recompute as original_recompute
from .boundary_yaw_plan import plan


def recompute(row,layout,directory):
    original=row['original_prediction'];v=original['predictor_inputs'];robot,routes,checked=resources(directory)
    p=SimpleNamespace(t=row['input_cutoff_tick']+1,layout=layout,last_target=np.asarray(v['last_issued']),robot=robot,routes=routes,B=v['box_m'],box_seen=v['box_seen_tick'])
    rebuilt=original_recompute(original,layout,directory)
    assert equivalent(rebuilt,original)
    return plan(p,Obs(q=np.asarray(v['q_measured']),rgb={},instruction=''),np.asarray(v['sphere_m']),v['hand_goals'],v['remaining_owned_ticks'],checked,rebuilt,row['available_search_s'])


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);rows=[e for e in ev if e['skill_event']=='choice27_yaw_rescue_prediction']
    if not rows:return dict(card=cid,status='not_reached',predictions=0)
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    errors=[];bad=[]
    for row in rows:
        t=row['input_cutoff_tick'];v=row['original_prediction']['predictor_inputs'];computed=recompute(row,layout,CANDIDATES/c['option'])
        again=recompute(dict(row,future_score=True,future_object=[999]*3),layout,CANDIDATES/c['option'])
        error=max(float(np.max(abs(q[t]-v['q_measured']))),float(np.max(abs(a[t-1]-v['last_issued']))));errors.append(error)
        if error>1e-8 or not equivalent(computed,row) or not equivalent(computed,again):bad.append(dict(tick=t,reason='prediction_or_cutoff',input_error_rad=error))
        issued=next(e for e in ev if e['skill_event']=='choice27_away_prediction' and e['tick']==t)
        expected=computed['selected'] if row['enabled'] and computed['selected'] is not None else row['original_prediction']['selected']
        if not equivalent(expected,issued['selected']):bad.append(dict(tick=t,reason='resolved_choice'))
    commands=[e for e in ev if e['skill_event']=='choice27_away_command'];ce=[]
    for e in commands:
        t=e['input_cutoff_tick'];error=max(float(np.max(abs(q[t]-e['q_measured']))),float(np.max(abs(a[t-1]-e['previous_target']))),float(np.max(abs(a[t]-e['target']))));ce.append(error)
        if error>2e-7 or e['ACT_calls']!=0:bad.append(dict(tick=t,reason='command_or_ACT',error_rad=error))
    result=dict(card=cid,status='verified' if not bad else 'mismatch',predictions=len(rows),feasible_rescues=sum(e['selected'] is not None for e in rows),enabled_rescues=sum(e['enabled'] and e['selected'] is not None for e in rows),commands=len(commands),max_input_error_rad=max(errors),max_command_error_rad=max(ce,default=None),mismatches=bad,source_sha256=sha(run/'policy.log'),scope='Original yaw search and complete boundary rescue independently recomputed; source q/issued target and actual rotation commands checked. Future private scores/objects invariant. Identity/contact and physical success not implied.')
    write(SP/f'{cid}_boundary_yaw_cutoff.json',result);return result


if __name__=='__main__':
    for cid in sys.argv[1:]:print(audit(cid))
