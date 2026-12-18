"""Production helper comparison on identical legal historical inputs, not physical rollout."""
import sys, os, contextlib, importlib.util
import numpy as np, h5py
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.control import JointLayout, Obs
from .state import SP, CANDIDATES, candidate_hash

def main(name):
    candidate=CANDIDATES/name
    sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'))
    os.chdir(PROJECT/'data/Bench2Dex')
    from controller import Policy
    spec=importlib.util.spec_from_file_location('frozen_brake',CANDIDATES/'residual_brake_v5/early_brake.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    rows=[]
    development=read(SP/'residual_boundary_development.json')
    for cid in ['R089','R096','C006']:
        c=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json')
        run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
        layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
        p=Policy(layout);base=old.EarlyBrake();path=next((run/'recordings').rglob('*.hdf5'))
        warning=next(r['first_prediction']['input_cutoff_tick'] for r in development['rows'] if r['card']==cid)
        differences=[];first=None
        with h5py.File(path) as f,open(SP/f'{name}_{cid}_replay.log','w') as sink:
            for tick in range(400,warning+13):
                p.t=tick+1;p.last_target=f['action/commanded'][tick-1]
                obs=Obs(q=f['robot/qpos'][tick],rgb={},instruction='')
                nominal=f['action/commanded'][tick].astype(float)
                with contextlib.redirect_stdout(sink):
                    A=base.step(p,obs,nominal);B=p.early_brake.step(p,obs,nominal)
                delta=float(np.max(abs(B-A)));differences.append(delta)
                if delta>1e-6 and first is None:first=tick
        row=dict(card=cid,warning_tick=warning,first_command_difference_tick=first,
                 prefix_equal=all(d<1e-12 for d in differences[:warning-400]),
                 maximum_command_difference_rad=max(differences),ACT_extra_calls=p.act_queries,
                 source_sha256=sha(path))
        assert row['prefix_equal'] and first is not None and first>=warning and p.act_queries==0
        rows.append(row);print(row,flush=True)
    changed=[]
    parent=CANDIDATES/'residual_brake_v5'
    for path in candidate.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            rel=path.relative_to(candidate)
            if not (parent/rel).exists() or sha(path)!=sha(parent/rel):changed.append(str(rel))
    assert sorted(changed)==['PROVENANCE.md','brake_mode.py','candidate.yaml','early_brake.py']
    write(SP/f'{name}_first400_identity.json',dict(candidate_hash=candidate_hash(candidate),
          inherited_exact_guard='controller.Policy.act returns before EarlyBrake for t<=400',
          changed_files=changed,prior_proof_sha256=sha(SP/'residual_brake_v5_first400_identity.json'),
          historical_success_failure_boundary_proof_sha256=sha(SP/'additional_first400_equivalence.json')))
    write(SP/f'{name}_divergence.json',dict(candidate_hash=candidate_hash(candidate),legal_inputs_only=True,
          actual_offline_command_divergence=True,rows=rows,scope='Same-input production helper; after fork recorded feedback is not physical child feedback. No additional ACT inference.'))

if __name__=='__main__':main(sys.argv[1])
