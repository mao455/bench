"""Independent recorded-input forecast replay; future objects and scores stay outside it."""
import copy
import numpy as np,h5py
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP
from .preshape_boundary import forecast

def recompute(row,geometry):
    values=row['predictor_inputs']
    return forecast(geometry,values['names'],values['nominal_reference'],values['folded_reference'])

def check_event(row,geometry=None):
    geometry=geometry or Geometry();computed=recompute(row,geometry);differences=[]
    for key,value in computed.items():
        expected=row[key]
        equal=value==expected if value is None or isinstance(value,(str,bool)) else np.allclose(value,expected,rtol=0,atol=1e-8)
        if not equal:differences.append(key)
    future=copy.deepcopy(row);future['future_objects']={'golf':[999.,999.,999.]};future['future_score']={'success':not bool(row.get('forecast_C_G'))};future['future_RGB']='corrupted_future_frames'
    invariant=recompute(future,geometry)==computed
    changed=copy.deepcopy(row);changed['predictor_inputs']['folded_reference']=changed['predictor_inputs']['nominal_reference'].copy();control=recompute(changed,geometry)
    current_control=control['drift_norm_mm']<1e-8 and (computed['drift_norm_mm']<1e-8 or control['drift_norm_mm']!=computed['drift_norm_mm'])
    return dict(current_input_control_verified=current_control,matches=not differences,fields_different=differences,future_mutation_invariant=invariant,input_cutoff_tick=row['input_cutoff_tick'])

def audit(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    row=next((e for e in events(run,ep) if e['skill_event']=='choice27_preshape_prediction'),None)
    if row is None:return dict(card=cid,status='not_reached')
    if 'predictor_inputs' not in row:return dict(card=cid,status='missing_raw_forecast_inputs')
    result=check_event(row);tick=row['input_cutoff_tick'];names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        q_error=float(np.max(abs(np.asarray(row['q_measured'])-f['robot/qpos'][tick])))
        previous_error=float(np.max(abs(np.asarray(row['last_issued'])-f['action/commanded'][tick-1])))
    valid=result['matches'] and result['future_mutation_invariant'] and result['current_input_control_verified'] and q_error<1e-8 and previous_error<1e-8 and names==row['predictor_inputs']['names'] and row['before_divergent_action']
    result.update(card=cid,status='verified' if valid else 'mismatch',q_max_difference_rad=q_error,last_issued_max_difference_rad=previous_error,source_sha256=sha(run/'policy.log'),scope='Pure hand-model forecast from recorded preaction vectors. No full raw-RGB reconstruction claim; ACT proposal generation is separately source-audited.')
    write(SP/f'{cid}_preshape_cutoff.json',result);return result

if __name__=='__main__':
    import sys,json
    for cid in sys.argv[1:]:print(json.dumps(audit(cid),ensure_ascii=False))
