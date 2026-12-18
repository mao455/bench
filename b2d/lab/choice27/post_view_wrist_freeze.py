"""Freeze actual first400 and first wrist-command fork before physics."""
import numpy as np
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP,CANDIDATES,candidate_hash


def build():
    out=[];parent=CANDIDATES/'active_view_v22'
    for name in ['active_view_v22r','wrist_view_v23']:
        checks=[]
        for cid in ['C053','C065','C069']:
            stem=SP/f'{name}_{cid}_active_view_prefix';ref=SP/f'active_view_v22_{cid}_{"active_view_prefix" if cid=="C069" else "actual_policy"}'
            a=np.load(stem.with_suffix('.npz'))['actions'][:400];b=np.load(ref.with_suffix('.npz'))['actions'][:400];ad=read(stem.with_suffix('.json'));bd=read(ref.with_suffix('.json'));assert len(a)==400 and a.shape==b.shape and np.array_equal(a,b);assert ad['states'][:400]==bd['states'][:400]
            checks.append(dict(card=cid,frames=400,commands_exact=True,states_exact=True,ACT_calls=ad['states'][399]['act_queries'],source_sha256=ad['source_sha256']))
        proof=read(SP/f'{name}_C105_post_view_wrist_proof.json');assert proof['candidate_hash']==candidate_hash(CANDIDATES/name)
        if name=='active_view_v22r':assert proof['first_fork'] is None and max(r['parent_reconstruction_difference_rad'] for r in proof['rows'])<1e-6
        else:assert proof['first_fork']==527 and proof['rows'][-1]['parent_reconstruction_difference_rad']>1e-4 and proof['rows'][-1]['phase']=='align' and not proof['rows'][-1]['done']
        changed=[str(p.relative_to(CANDIDATES/name)) for p in (CANDIDATES/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts and (not (parent/p.relative_to(CANDIDATES/name)).exists() or sha(p)!=sha(parent/p.relative_to(CANDIDATES/name)))]
        assert set(changed)=={'geometric_capture.py','post_view_wrist_mode.py','candidate.yaml','PROVENANCE.md'}
        r=dict(candidate_hash=candidate_hash(CANDIDATES/name),legal_inputs_only=True,actual_offline_command_divergence=proof['actual_offline_command_divergence'],first400_behavior_changed=False,prefix=checks,actual_capture_proof_sha256=sha(SP/f'{name}_C105_post_view_wrist_proof.json'),first_fork=proof['first_fork'],command_difference_rad=proof['rows'][-1]['parent_reconstruction_difference_rad'],changed_files=changed,prediction_source_sha256=sha(PROJECT/'b2d/lab/choice27/post_view_wrist.py'),scope='Actual Policy first400 same input, actual Capture on current lossless wrist history until first changed command. All original guards retained; no physical benefit claimed from replay.')
        write(SP/f'{name}_post_view_wrist_divergence.json',r);out.append(r)
    return out

if __name__=='__main__':
    for r in build():print(r)
