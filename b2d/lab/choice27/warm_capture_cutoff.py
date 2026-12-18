"""Independent preaction history/model replay; no private object states."""
import copy
import sys
from functools import lru_cache
from types import SimpleNamespace
import h5py
import numpy as np
from b2d.control import JointLayout, Obs
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from .state import SP, CANDIDATES
from .warm_capture_boundary import forecast, history_gate


def equivalent(a,b):
    if isinstance(a,dict):return set(a)<=set(b) and all(equivalent(v,b[k]) for k,v in a.items())
    if isinstance(a,(list,tuple)):return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a,(str,bool)) or a is None:return a==b
    return bool(np.isclose(a,b,rtol=0,atol=1e-7))


@lru_cache(maxsize=4)
def resources(directory):
    sys.path.insert(0,str(directory))
    from robot import Robot
    from routes import Routes
    from tracking_guard import checked
    sys.path.pop(0)
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'
    robot=Robot(urdf)
    return robot,Routes(robot,urdf),checked


def recompute(row, layout, directory):
    sys.path.insert(0,str(directory))
    from golf_memory import SphereMemory
    sys.path.pop(0)
    robot,routes,checked=resources(directory)
    v=row['predictor_inputs'];memory=SphereMemory();memory.tracks=copy.deepcopy(row['input_history'])
    original=copy.deepcopy(memory.tracks)
    p=SimpleNamespace(t=row['input_cutoff_tick']+1,layout=layout,last_target=np.array(v['last_issued']),robot=robot,
                      routes=routes,golf_local=np.array(read(directory/'capture_prior.json')['held_center_local_m']),
                      golf_observer=SimpleNamespace(memory=memory,plane=None if v['support_plane'] is None else np.array(v['support_plane'])))
    result=forecast(p,Obs(q=np.array(v['q_measured']),rgb={},instruction=''),checked)
    history_unchanged=equivalent(original,memory.tracks)
    future=copy.deepcopy(row['condition_inputs']);future.update(future_objects=[999]*3,future_score=True,future_RGB='mutated')
    invariant=history_gate(future)==history_gate(row['condition_inputs'])
    negative=dict(row['condition_inputs'],observation_age_ticks=11)
    return dict(matches=equivalent(result,row),history_read_only=history_unchanged,
                future_mutation_invariant=invariant,current_negative_control=not history_gate(negative)['eligible_history'],
                timestamps_causal=all(h['tick']<=row['input_cutoff_tick'] for h in original),
                first_disagreement=next((k for k,v in result.items() if not equivalent(v,row.get(k))),None))


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    rows=[e for e in events(run,ep) if e['skill_event']=='choice27_supported_prediction']
    if not rows:return dict(card=cid,status='not_reached',predictions=0)
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    errors=[];bad=[]
    for row in rows:
        t=row['input_cutoff_tick'];v=row['predictor_inputs'];check=recompute(row,layout,CANDIDATES/c['option'])
        err=max(float(np.max(abs(q[t]-np.array(v['q_measured'])))),float(np.max(abs(a[t-1]-np.array(v['last_issued'])))))
        errors.append(err)
        if not all(check[k] for k in ['matches','history_read_only','future_mutation_invariant','current_negative_control','timestamps_causal']) or err>1e-8 or not row['before_divergent_action']:
            bad.append(dict(tick=t,check=check,input_error_rad=err))
    result=dict(card=cid,status='verified' if not bad else 'mismatch',predictions=len(rows),eligible=sum(r['eligible'] for r in rows),
                mismatches=bad,max_input_error_rad=max(errors),source_sha256=sha(run/'policy.log'),
                scope='Recorded prior visual histories, current q and previous actual commands; independently rerun history selection and nominal route. Source/timing audited, JPEG does not recreate live raw RGB or independently establish the selected sphere identity.')
    write(SP/f'{cid}_supported_cutoff.json',result);return result


if __name__=='__main__':
    import json
    for cid in sys.argv[1:]:print(json.dumps(audit(cid),ensure_ascii=False))
