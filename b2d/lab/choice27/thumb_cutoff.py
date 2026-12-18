"""Verify the frozen thumb prediction from archived preaction legal vectors."""
import copy
import numpy as np
import h5py
from b2d.lab.core import LAB, read, lines, write, sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP
from .thumb_boundary import forecast, references


def check(row,geometry=None):
    geometry=geometry or Geometry()
    def recompute(r):
        v=r['predictor_inputs'];return forecast(geometry,v['names'],v['baseline'],v['folded'])
    expected=recompute(row);mismatch=[]
    for k,v in expected.items():
        if v is None or isinstance(v,(str,bool)):
            equal=v==row[k]
        else:equal=np.allclose(v,row[k],atol=1e-8,rtol=0)
        if not equal:mismatch.append(k)
    altered=copy.deepcopy(row);altered.update(future_score=False,future_RGB='changed',future_object_pose=[900,900,900])
    invariant=expected==recompute(altered)
    control=copy.deepcopy(row);control['predictor_inputs']['folded']=control['predictor_inputs']['baseline'].copy()
    negative=abs(recompute(control)['nominal_thumb_surface_lift_mm'])<1e-8
    names=row['predictor_inputs']['names'];a,b=references(names,row['raw_ACT_proposal'])
    source=np.allclose(a,row['predictor_inputs']['baseline'],atol=1e-8,rtol=0) and np.allclose(b,row['predictor_inputs']['folded'],atol=1e-8,rtol=0)
    return dict(matches=not mismatch,different=mismatch,future_mutation_invariant=invariant,current_input_negative_control=negative,raw_proposal_reference_matches=bool(source))


def audit(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];path=run/'audit/choice27_thumb_predictions.jsonl';rows=lines(path)
    if not rows:return dict(card=cid,status='not_reached')
    if len(rows)!=1:raise ValueError('Prediction must be once per first approach')
    row=rows[0];result=check(row);tick=row['input_cutoff_tick']
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        qerr=float(np.max(abs(np.asarray(row['q_measured'])-f['robot/qpos'][tick])))
        aerr=float(np.max(abs(np.asarray(row['last_issued'])-f['action/commanded'][tick-1])))
    valid=all(result[k] for k in ['matches','future_mutation_invariant','current_input_negative_control','raw_proposal_reference_matches']) and qerr<1e-8 and aerr<1e-8 and row['known_before_action'] and row['after_single_policy_call_before_RPC_reply']
    result.update(card=cid,status='verified' if valid else 'mismatch',q_max_error_rad=qerr,previous_target_max_error_rad=aerr,input_cutoff_tick=tick,source_sha256=sha(path))
    write(SP/f'{cid}_thumb_cutoff.json',result);return result


if __name__=='__main__':
    import sys,json
    for cid in sys.argv[1:]:print(json.dumps(audit(cid)))
