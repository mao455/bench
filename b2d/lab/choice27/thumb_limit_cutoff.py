"""Independent replay of every preaction thumb-limit forecast and its input cutoff."""
import copy
import h5py,numpy as np
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP
from .thumb_limit_boundary import forecast


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    rows=[e for e in events(run,ep) if e['skill_event']=='choice27_thumb_limit_prediction']
    if not rows:return dict(card=cid,status='not_reached',predictions=0)
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];mismatches=[];errors=[]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        q=f['robot/qpos'][:];a=f['action/commanded'][:]
    for e in rows:
        tick=e['input_cutoff_tick'];inputs=e['predictor_inputs'];computed=forecast(inputs)
        equal=all(computed[k]==e[k] for k in computed)
        future=copy.deepcopy(inputs);future.update(future_objects=[999,999,999],future_score=True,future_RGB='changed')
        invariant=forecast(future)==computed
        negative=copy.deepcopy(inputs);negative['last']=negative['q'].copy();control=not forecast(negative)['eligible']
        ids=[names.index(n) for n in inputs['names']]
        err=max(float(np.max(abs(np.asarray(inputs['q'])-q[tick,ids]))),float(np.max(abs(np.asarray(inputs['last'])-a[tick-1,ids]))),float(np.max(abs(np.asarray(inputs['lower'])-np.asarray(layout['lower'])[ids]))))
        if inputs['previous'] is not None:err=max(err,float(np.max(abs(np.asarray(inputs['previous'])-q[tick-1,ids]))))
        if inputs['earlier'] is not None:err=max(err,float(np.max(abs(np.asarray(inputs['earlier'])-q[tick-2,ids]))))
        errors.append(err)
        if not(equal and invariant and control and err<1e-8 and e['known_before_action'] and e['before_divergent_action']):mismatches.append(tick)
    result=dict(card=cid,status='verified' if not mismatches else 'mismatch',predictions=len(rows),eligible_predictions=sum(e['eligible'] for e in rows),first_eligible_tick=next((e['input_cutoff_tick'] for e in rows if e['eligible']),None),mismatch_ticks=mismatches,maximum_input_alignment_error_rad=max(errors),future_mutation_and_current_negative_control_pass=not mismatches,source_sha256=sha(run/'policy.log'),scope='All named3-joint q histories, issued targets and lower limits align with original record. Forecast recomputed without future objects/images/scores. No full RGB reconstruction claim.')
    write(SP/f'{cid}_thumb_limit_cutoff.json',result);return result


if __name__=='__main__':
    import sys,json
    for cid in sys.argv[1:]:print(json.dumps(audit(cid)))
