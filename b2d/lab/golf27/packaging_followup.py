"""Repair a demonstrated pre-simulation packaging failure without resetting evidence."""
import copy,random
from pathlib import Path
from b2d.lab.core import PROJECT,LAB,read,write,sha,LabError
from .state import SP,candidate_hash,budget
from .auto_state import register_plan
from .stop_policy import admit_batch

def choose(obs):
    return 'repeat_repaired_execution' if all(obs.get(k) is True for k in ['startup_manifest_failure','constructor_passed','control_identical']) else 'reassess_without_dispatch'

def admit(path):
    p=read(path);source=PROJECT/p['evidence_source'];e=read(source)
    if sha(source)!=p['evidence_sha256'] or choose(e['selection_observation'])!='repeat_repaired_execution':raise LabError('Packaging evidence does not permit dispatch')
    pre=PROJECT/p['preflight']['source'];proof=PROJECT/p['control_opportunity']['source']
    if sha(pre)!=p['preflight']['sha256'] or sha(proof)!=p['control_opportunity']['sha256']:raise LabError('Packaging proof drift')
    h=candidate_hash(PROJECT/p['candidates']['B']['path'])
    if h!=read(pre)['candidate_sha256'] or h!=read(proof)['candidate_sha256']:raise LabError('Actual tested package differs')
    admit_batch(budget(),len(p['slots']))
    return register_plan(Path(path))

def build(lock):
    dest=SP/'plans/H012.json'
    if dest.exists():return dest
    prior_path=SP/'batch_reviews/G011.json'
    if not prior_path.exists():raise LabError('Finish the existing allocation before selecting repaired execution')
    prior=read(prior_path);old=read(SP/'plans/H011.json');batch=read(SP/'batches/G011.json');source=PROJECT/'research/work/golf27/B/rep1/mesh_cartesian_v1';candidate=source.with_name('mesh_cartesian_v2');pre_path=SP/'preflight/mesh_cartesian_v2.json';pre=read(pre_path);same=all(sha(p)==sha(candidate/p.name) for p in source.iterdir() if p.is_file() and p.suffix in ['.py','.json']);failures=[];sources=[prior_path,pre_path,SP/'preload_audits/G010_review_v2.json']
    for c in batch['cards']:
        if c['arm']!='B':continue
        run=LAB/'runs'/c['run_id'];status=read(run/'status.json');log=(run/'policy.log').read_text(errors='replace');bad=status.get('state')=='failed' and not status.get('simulator_pid') and 'FileNotFoundError' in log and 'candidate.yaml' in log;failures.append(bad);sources.extend([run/'status.json',run/'policy.log'])
    obs=dict(startup_manifest_failure=any(failures),constructor_passed=pre.get('constructor_completed') is True and pre.get('ACT_calls')==0,control_identical=same)
    if choose(obs)!='repeat_repaired_execution':raise LabError('Evidence requires '+choose(obs))
    proof=read(SP/'cartesian_probe.json');proof.update(candidate_sha256=candidate_hash(candidate),packaging_repair=dict(source_sha256=sha(SP/'cartesian_probe.json'),python_and_json_identical=same,preflight_sha256=sha(pre_path)));proof_path=SP/'cartesian_proof_packaged.json';write(proof_path,proof);sources.append(proof_path)
    candidates=copy.deepcopy(old['candidates']);candidates['B']=dict(path=str(candidate.relative_to(PROJECT)),sha256=candidate_hash(candidate));seed=random.SystemRandom().getrandbits(64);order=['A','B'];random.Random(seed).shuffle(order);selected=dict(method='mesh_cartesian_v2',design=old['design'],candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]);counter=dict(obs,constructor_passed=False);alternative=dict(method='reassess_without_dispatch',design='offline_only',candidates={},slots=[]);refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in sources];evidence=SP/'evidence/H012_packaging_selection.json';write(evidence,dict(selection_observation=obs,sources=refs,selected=choose(obs),counterexample_test=dict(before=choose(obs),after=choose(counter)),reason='The challenger failed before simulator launch because its production manifest was absent. The identical controller now passes the production manifest/import/constructor boundary. Prior charged failure and all physical counterexamples remain; no mechanism verdict is inferred from startup failure.'))
    plan=copy.deepcopy(old);plan.update(**selected,tools_lock=lock,evidence_source=str(evidence.relative_to(PROJECT)),evidence_sha256=sha(evidence),selection_observation=obs,selection_rules=[dict(when=obs,plan=selected),dict(when=counter,plan=alternative)],chosen_plan=selected,control_opportunity=dict(source=str(proof_path.relative_to(PROJECT)),sha256=sha(proof_path)),preflight=dict(source=str(pre_path.relative_to(PROJECT)),sha256=sha(pre_path)),assignment=dict(seed=seed,order=order,scope='allocation only'),difference='Packaging repair only relative to the failed v1; Python and JSON control files unchanged; original H011 approach hypothesis and rejection conditions retained')
    plan['inherited_counterexamples'] += [dict(**r,reason='Failed allocation and actual loader test are inherited without resetting mechanism history') for r in refs];write(dest,plan);return dest

if __name__=='__main__':
    import sys
    path=build(sys.argv[1]);print(path)
    if '--register' in sys.argv:print(admit(path)['id'])
