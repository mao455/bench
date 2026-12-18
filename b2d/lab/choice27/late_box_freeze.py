"""Freeze actual unchanged first400, parent commands and actual late-box fork."""
import numpy as np
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP,CANDIDATES,candidate_hash


def build():
 result=[]
 for name in ['rotation_view_v24r','late_box_v25']:
  checks=[]
  for cid in ['C053','C065','C069']:
   a=SP/f'{name}_{cid}_active_view_prefix';b=SP/f'rotation_view_v24_{cid}_active_view_prefix';aa=np.load(a.with_suffix('.npz'))['actions'];bb=np.load(b.with_suffix('.npz'))['actions'];ad=read(a.with_suffix('.json'));bd=read(b.with_suffix('.json'));assert len(aa)==400 and np.array_equal(aa,bb) and ad['states']==bd['states'];checks.append(dict(card=cid,commands_exact=True,states_exact=True,ACT_calls=ad['states'][-1]['act_queries'],source_sha256=ad['source_sha256']))
  proof=read(SP/f'{name}_C113_late_box_proof.json');raw=read(SP/f'{name}_late_box_raw_proof.json');assert proof['candidate_hash']==candidate_hash(CANDIDATES/name) and raw['status']=='verified'
  if name=='rotation_view_v24r':assert proof['first_fork'] is None and max(x['command_difference_rad'] for x in proof['rows'])<1e-6
  else:assert proof['first_fork']==404 and proof['rows'][-1]['phase']=='await_box' and proof['rows'][-1]['command_difference_rad']>1e-4
  changed=[str(p.relative_to(CANDIDATES/name)) for p in (CANDIDATES/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts and (not (CANDIDATES/'rotation_view_v24'/p.relative_to(CANDIDATES/name)).exists() or sha(p)!=sha(CANDIDATES/'rotation_view_v24'/p.relative_to(CANDIDATES/name)))];assert set(changed)=={'first_ball.py','late_box_mode.py','act_component.json','candidate.yaml','PROVENANCE.md'}
  out=dict(candidate_hash=candidate_hash(CANDIDATES/name),legal_inputs_only=True,actual_offline_command_divergence=proof['actual_offline_command_divergence'],first400_behavior_changed=False,prefix=checks,first_fork=proof['first_fork'],command_difference_rad=proof['rows'][-1]['command_difference_rad'],raw_proof=raw,changed_files=changed,prediction_source_sha256=sha(PROJECT/'b2d/lab/choice27/late_box.py'),scope='Actual loaded Policy first400, same-state production first_ball command untilfirstfork, currentRGB/q causal model andfuturemutation. Candidate first_ball source SHA legitimately changed only in new manifests; guard remains enabled, behavior prefix proved. No child physics claimed.')
  write(SP/f'{name}_late_box_divergence.json',out);result.append(out)
 return result
if __name__=='__main__':
 for x in build():print(x['candidate_hash'],x['first_fork'],x['command_difference_rad'])
