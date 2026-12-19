"""Small admission adapter: derived review scope must reach the real registrar."""
from pathlib import Path
from b2d.lab.core import PROJECT,read,sha,LabError
from .auto_state import register_plan

def command_ready(proof):
    return (proof.get('kind')=='same_input_production' and proof.get('first_command') is not None
            and isinstance(proof.get('parent_reconstruction_max_rad'),(int,float))
            and proof['parent_reconstruction_max_rad']<=1e-6
            and isinstance(proof.get('lead_physics_steps'),(int,float))
            and proof['lead_physics_steps']>=6 and proof.get('candidate_sha256') is not None)

def admit(plan_path):
    p=read(plan_path)
    for key in ['decision_scope','control_opportunity']:
        ref=p.get(key)
        if not ref:raise LabError('Missing current '+key+' evidence; remain offline')
        source=PROJECT/ref['source']
        if sha(source)!=ref['sha256']:raise LabError(key+' evidence changed')
    scope=read(PROJECT/p['decision_scope']['source']);proof=read(PROJECT/p['control_opportunity']['source'])
    if sha(PROJECT/scope['source'])!=scope['source_sha256']:raise LabError('Original reviewed evidence drift')
    if not command_ready(proof):raise LabError('No verified timely final-command opportunity; do not allocate a Full run')
    challenger=p.get('candidates',{}).get('B',{})
    if challenger.get('sha256')!=proof['candidate_sha256']:raise LabError('Opportunity belongs to another controller')
    # Original registrar still enforces all budgets, locks, reserve/snapshot and evidence rules.
    return register_plan(Path(plan_path))

if __name__=='__main__':
    import sys
    b=admit(sys.argv[1]);print(b['id'],[c['id'] for c in b['cards']])
