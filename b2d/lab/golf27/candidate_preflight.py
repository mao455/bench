"""Exercise the production YAML/import/Policy-constructor boundary, without ACT or sim."""
import sys,os,importlib.util
from pathlib import Path
import yaml
from b2d.lab.core import PROJECT,write,sha,within,LabError
from .state import SP,candidate_hash

def manifest(candidate):
    candidate=Path(candidate).resolve();spec=yaml.safe_load((candidate/'candidate.yaml').read_text())
    if spec.get('input_fields')!=['q','rgb','instruction']:raise LabError('Candidate input permission mismatch')
    entry=(candidate/spec['entry']).resolve()
    if not entry.is_relative_to(candidate) or not entry.is_file():raise LabError('Invalid candidate entry')
    return spec,entry

def run(path):
    candidate=within(PROJECT/path,PROJECT/'research/work',True);spec,entry=manifest(candidate);upstream=PROJECT/'data/Bench2Dex';os.chdir(upstream);sys.path.insert(0,str(upstream));sys.path.append(str(candidate));loader=importlib.util.spec_from_file_location('lab_candidate',entry);module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module);policy=module.Policy();calls=getattr(policy,'act_queries',0)
    if calls:raise LabError('Constructor unexpectedly invoked ACT')
    result=dict(candidate=str(candidate.relative_to(PROJECT)),candidate_sha256=candidate_hash(candidate),manifest_sha256=sha(candidate/'candidate.yaml'),entry_sha256=sha(entry),constructor_completed=True,ACT_calls=calls,simulation_calls=0,scope='same manifest checks, import mechanism and Policy() call as production service; no socket, simulator, reset or action was invoked')
    write(SP/'preflight'/f'{candidate.name}.json',result);print(result);return result

if __name__=='__main__':run(sys.argv[1])
