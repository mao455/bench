"""Actual controller comparisons before boundary-yaw physical registration."""
import json
import numpy as np
from b2d.control import JointLayout
from b2d.lab.core import LAB,PROJECT,read,write,sha
from .state import SP,CANDIDATES,candidate_hash
from .identity_proof import events
from .identity_cutoff import equivalent
from .boundary_yaw_cutoff import recompute


def build():
    methods=['issued_gate_v16s','boundary_yaw_v20'];cases=['C065','C062'];summary=[]
    old=np.load(SP/'issued_gate_v16r_C065_actual_policy.npz')['actions'];A=np.load(SP/'issued_gate_v16s_C065_actual_policy.npz')['actions'];assert np.array_equal(old,A)
    for method in methods:
        checks=[]
        for cid in cases:
            stem=SP/f'{method}_{cid}_actual_policy';ref=SP/f'{methods[0]}_{cid}_actual_policy';a=np.load(str(stem)+'.npz')['actions'];b=np.load(str(ref)+'.npz')['actions'];data=read(str(stem)+'.json');base=read(str(ref)+'.json')
            assert np.array_equal(a[:400],b[:400]) and data['states'][:400]==base['states'][:400]
            if cid=='C062':assert np.array_equal(a,b) and data['states']==base['states']
            c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));rows=[e for e in events(stem.with_suffix('.log')) if e['skill_event']=='choice27_yaw_rescue_prediction']
            for row in rows:
                result=recompute(row,layout,CANDIDATES/method);mutated=recompute(dict(row,future_score=True,future_objects=[999]*3),layout,CANDIDATES/method)
                assert equivalent(result,row) and equivalent(result,mutated)
                t=row['input_cutoff_tick'];assert np.array_equal(a[t-1],row['original_prediction']['predictor_inputs']['last_issued'])
            delta=np.max(abs(a-b),axis=1);changed=np.flatnonzero(delta>1e-7)
            checks.append(dict(card=cid,frames=len(a),first400_commands_equal=True,first400_parent_states_equal=True,normal_original_choice_all_commands_equal=bool(np.array_equal(a,b)) if cid=='C062' else None,first_actual_command_difference=None if not len(changed) else int(changed[0]),maximum_across_method_command_difference_rad=float(delta.max()),forecasts_verified=len(rows),ACT_calls=data['states'][-1]['act_queries']))
        out=dict(candidate_hash=candidate_hash(CANDIDATES/method),legal_inputs_only=True,actual_offline_command_divergence=any(c['first_actual_command_difference'] is not None for c in checks),prediction_source_sha256=sha(PROJECT/'b2d/lab/choice27/boundary_yaw_plan.py'),checks=checks,A_old_identity=True,scope='Actual Policy.act with identical recorded RGB/q. Preserves every tested command on the normal originally-selected-yaw history. Parent feedback after divergence is not child physics. Across-method command difference is not a per-step slew.')
        write(SP/f'{method}_first400_identity.json',out);write(SP/f'{method}_divergence.json',out);summary.append(dict(method=method,checks=checks))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':build()
