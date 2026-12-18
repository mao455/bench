"""Join actual-policy prefix and production-Capture proofs before registration."""
import numpy as np
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP,CANDIDATES,candidate_hash


def build():
    parent=CANDIDATES/'issued_gate_v16t';reports=[]
    for method in ['issued_gate_v16u','active_view_v22']:
        directory=CANDIDATES/method;prefix=[]
        for cid in ['C053','C065','C069']:
            suffix='active_view_prefix' if cid=='C069' else 'actual_policy'
            stem=SP/f'{method}_{cid}_{suffix}';ref=SP/f'issued_gate_v16t_{cid}_{suffix}'
            a=np.load(stem.with_suffix('.npz'))['actions'][:400];b=np.load(ref.with_suffix('.npz'))['actions'][:400]
            ad=read(stem.with_suffix('.json'));bd=read(ref.with_suffix('.json'))
            assert a.shape==b.shape and len(a)==400 and np.array_equal(a,b)
            assert ad['states'][:400]==bd['states'][:400]
            prefix.append(dict(card=cid,frames=400,commands_exact=True,control_states_exact=True,ACT_calls=ad['states'][399]['act_queries'],source_sha256=ad['source_sha256']))
        cases=[]
        for cid in ['C073','C084','C082','C061','C065','C068']:
            p=SP/f'{method}_{cid}_active_view_proof.json';r=read(p);a=read(SP/f'issued_gate_v16u_{cid}_active_view_proof.json')
            delta=float(np.max(abs(np.asarray(r['rows'][0]['target'])-np.asarray(a['rows'][0]['target']))))
            if method=='issued_gate_v16u' or cid in ['C065','C068']:assert r['first_command_error_to_live_rad']<1e-6
            if method=='active_view_v22' and cid in ['C073','C084']:assert delta>1e-4 and r['selected']
            if cid=='C082':assert not r['selected']
            if method=='active_view_v22' and cid in ['C073','C084','C061']:assert r['rows'][-1]['done'] and r['rows'][-1]['reason']=='active_view_current_observation_unconfirmed_handoff'
            cases.append(dict(card=cid,tick=r['tick'],first_command_difference_rad=delta,parent_reconstruction_error_rad=a['first_command_error_to_live_rad'],selected=r['selected'],cutoff_verified=r['cutoff_verified'],normal_path=r['normal_path'],negative_fixture_exit=r['rows'][-1]['reason'],proof_sha256=sha(p)))
        changed=[str(p.relative_to(directory)) for p in directory.rglob('*') if p.is_file() and '__pycache__' not in p.parts and (not (parent/p.relative_to(directory)).exists() or sha(p)!=sha(parent/p.relative_to(directory)))]
        assert set(changed)=={'active_view_mode.py','controller.py','geometric_capture.py','candidate.yaml','PROVENANCE.md'}
        out=dict(candidate_hash=candidate_hash(directory),legal_inputs_only=True,actual_offline_command_divergence=any(c['first_command_difference_rad']>1e-4 for c in cases),first400_behavior_changed=False,prefix=prefix,capture_cases=cases,changed_candidate_files=changed,prediction_source_sha256=sha(PROJECT/'b2d/lab/choice27/active_view.py'),scope='Actual Policy.act first400 on same archived RGB/q; actual production Capture.step at known branch with parent reconstruction. Metadata-only candidate.yaml description corrected after initial numerical proof. Postfork ideal q and blank frames are negative fixtures, never physical success. C053 compressed RGB replay stays in approach, so it proves equal commands, not recreation of its original success.')
        write(SP/f'{method}_active_view_divergence.json',out);reports.append(out)
    return reports

if __name__=='__main__':
    for r in build():print(r['candidate_hash'],r['prefix'],r['capture_cases'])
