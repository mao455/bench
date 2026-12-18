"""Freeze actual production-policy divergence, history and first400 checks."""
import json,sys
import numpy as np
from b2d.lab.core import read,write,sha
from .state import SP,CANDIDATES,candidate_hash
from .identity_boundary import comparison
from .identity_cutoff import equivalent


def events(path):
    out=[]
    for line in path.read_text().splitlines():
        try:e=json.loads(line)
        except ValueError:continue
        if 'skill_event' in e:out.append(e)
    return out


def build():
    methods=['issued_gate_v16r','act_capture_v8x'];cases=['C061','C006','C062'];summary=[]
    old=np.load(SP/'issued_gate_v16_C061_actual_policy.npz')['actions']
    A=np.load(SP/'issued_gate_v16r_C061_actual_policy.npz')['actions'];assert np.array_equal(old,A)
    sys.path.insert(0,str(CANDIDATES/methods[0]));from golf_memory import SphereMemory;sys.path.pop(0)
    for method in methods:
        rows=[]
        for cid in cases:
            stem=SP/f'{method}_{cid}_actual_policy';refstem=SP/f'{methods[0]}_{cid}_actual_policy'
            a=np.load(str(stem)+'.npz')['actions'];b=np.load(str(refstem)+'.npz')['actions'];d=read(str(stem)+'.json');ref=read(str(refstem)+'.json')
            assert np.array_equal(a[:400],b[:400]) and d['states'][:400]==ref['states'][:400]
            delta=np.max(abs(a-b),axis=1);changed=np.flatnonzero(delta>1e-7);checks=0;new=SphereMemory()
            for e in events(stem.with_suffix('.log')):
                if e['skill_event'] not in ('choice27_identity_observation','choice27_identity_prediction'):continue
                t=e['input_cutoff_tick'];assert all(x['tick']<=t for x in e['old_history']+e['shape_history'])
                oldmem=SphereMemory();oldmem.tracks=e['old_history'];os=oldmem.select(t,np.array(e['anchor_m']))
                if e['skill_event']=='choice27_identity_observation':ns=new.update(t,e['shape_candidates'],np.array(e['anchor_m']));assert equivalent(new.tracks,e['shape_history'])
                else:ns=new.select(t,np.array(e['anchor_m']));assert np.array_equal(a[t-1],e['previous_target'])
                assert equivalent(os,e['old_selected']) and equivalent(ns,e['shape_selected']) and equivalent(comparison(os,ns),e)
                mutated=None if os is None else dict(os,future_score=True,future_object=[999]*3)
                assert comparison(mutated,ns)==comparison(os,ns);checks+=1
            rows.append(dict(card=cid,frames=len(a),first400_commands_equal=True,first400_parent_states_equal=True,first_actual_command_difference=None if not len(changed) else int(changed[0]),maximum_across_method_difference_rad=float(delta.max()),history_predictions_verified=checks,ACT_calls=d['states'][-1]['act_queries'],reference_ACT_calls=ref['states'][-1]['act_queries'],source_sha256=d['source_sha256']))
        out=dict(candidate_hash=candidate_hash(CANDIDATES/method),legal_inputs_only=True,actual_offline_command_divergence=any(x['first_actual_command_difference'] is not None for x in rows),checks=rows,A_frozen_v16_identity=True,scope='Actual Policy.act with single ACT query on same recorded RGB/q. Parent control-state/commands first400 identical; new shadow observer state is separate. Counterfactual uses recorded parent feedback after fork and is not child physics. Max across-method difference is not per-step slew. Shape candidate rejected before physical registration on221.210mm false identity.')
        write(SP/f'{method}_first400_identity.json',out);write(SP/f'{method}_divergence.json',out);summary.append(dict(method=method,checks=rows))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':build()
