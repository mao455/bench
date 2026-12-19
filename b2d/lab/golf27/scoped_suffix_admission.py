"""Admit suffix evidence without pretending to reconstruct the complete parent.

A replayed issued parent command is a valid shared suffix input. It does not
establish an identical physical prefix or a matched causal closed-loop effect.
Only explicitly randomized fresh-layout trials can use this narrower evidence.
"""
from pathlib import Path
from b2d.lab.core import PROJECT,read,sha,LabError
from .auto_state import register_plan
from .state import candidate_hash


def timely_rows(proof):
    if proof.get('kind')!='same_input_production_suffix':return []
    if proof.get('full_parent_reconstruction')!='unknown_not_attempted':return []
    return [r for r in proof.get('rows',[]) if r.get('first_command') and r['first_command'].get('controller_active') is True and r['first_command'].get('maximum_difference_rad',0)>1e-7 and isinstance(r.get('lead_physics_steps'),(int,float)) and r['lead_physics_steps']>=6 and r.get('extra_ACT_calls')==0]


def admit(path):
    p=read(path)
    if p.get('design')!='randomized_fresh_layouts_complete_golf_segment' or p.get('causal_scope')!='layout_level_only':raise LabError('Suffix evidence does not establish matched-state causal comparisons')
    for key in ['decision_scope','control_opportunity']:
        ref=p.get(key)
        if not ref or sha(PROJECT/ref['source'])!=ref['sha256']:raise LabError('Missing or changed '+key)
    scope=read(PROJECT/p['decision_scope']['source'])
    if sha(PROJECT/scope['source'])!=scope['source_sha256']:raise LabError('Original scope evidence changed')
    proof=read(PROJECT/p['control_opportunity']['source'])
    if not timely_rows(proof):raise LabError('No timely active protected production-suffix command')
    candidate=PROJECT/p['candidates']['B']['path'];parent=PROJECT/p['candidates']['A']['path']
    if proof['candidate_sha256']!=candidate_hash(candidate) or proof['candidate_sha256']!=p['candidates']['B']['sha256']:raise LabError('Candidate changed after suffix proof')
    # The supplied live parent boundary is explicit; shared parent source is checked.
    if sha(parent/'controller.py')!=sha(candidate/'baseline_controller.py'):raise LabError('Parent controller differs from replay boundary')
    for source in parent.iterdir():
        if source.is_file() and source.suffix in ['.py','.json'] and source.name!='controller.py':
            if not (candidate/source.name).is_file() or sha(source)!=sha(candidate/source.name):raise LabError('Parent dependency changed: '+source.name)
    return register_plan(Path(path))

if __name__=='__main__':
    import sys
    batch=admit(sys.argv[1]);print(batch['id'],[c['id'] for c in batch['cards']])
