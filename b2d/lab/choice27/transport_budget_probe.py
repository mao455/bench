"""Compare a pure ordering repair against recorded production route decisions."""
import sys,time,types
import numpy as np
from b2d.lab.core import PROJECT,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from b2d.control import JointLayout
from .state import SP,CANDIDATES


def reordered_source(code):
    line=next(l for l in code.splitlines() if 'goal=box+np.r_[offset,height]' in l)
    start=line.index('valid=max(eu,ee)<.008;');tickidx=line.index('ticks=int(')
    prefix=line[:start];validation=line[start:tickidx];ticks=line[tickidx:]
    replacement=prefix+ticks+'\n            if ticks>remaining:\n                attempts.append(dict(height_m=height,offset_m=offset.tolist(),estimated_ticks=ticks,remaining_ticks=int(remaining),skipped_reason="original time budget already rejects this route; geometry not evaluated"));continue\n            '+validation.rstrip(';')
    if code.count(line)!=1:raise ValueError('Unexpected production source; do not silently patch')
    return code.replace(line,replacement)


def main(cid):
    c=read(SP/'cards'/f'{cid}.json');source=CANDIDATES/c['option']/'sphere_route.py';sys.path.insert(0,str(source.parent))
    from robot import Robot
    r=read(SP/f'{cid}_transport_cost_probe.json');v=r['inputs'];assert sha(source)==r['source_sha256']
    module=types.ModuleType('choice27_budget_first_probe');exec(compile(reordered_source(source.read_text()),str(source)+'::offline_budget_first','exec'),module.__dict__)
    layout=JointLayout.from_dict(read(PROJECT/f'runs/lab/runs/{c["run_id"]}/audit/layout_episode_{c["episodes"][0]:06d}.json'));g=Geometry();robot=Robot(g.path);begin=time.monotonic()
    route,result=module.plan(robot,g,layout,np.asarray(v['q_measured']),np.asarray(v['last_issued']),np.asarray(v['held_local']),np.asarray(v['box']),v['radius'],v['remaining_ticks']);elapsed=time.monotonic()-begin
    equal=result['found']==r['result']['found'];max_difference=None
    if route is not None:
        original=r['route'];max_difference=max(float(np.max(abs(np.asarray(value)-np.asarray(original[key])))) for key,value in route.items())
        equal=equal and max_difference<1e-12 and result['selected']==r['result']['selected'] and result['searched']==r['result']['searched']
    else:
        equal=equal and [x['estimated_ticks'] for x in result['attempts']]==[x['estimated_ticks'] for x in r['result']['attempts']]
    if not equal:raise ValueError('Decision/route changed under purported ordering-only repair')
    out=dict(card=cid,original_wall_s=r['wall_s'],budget_first_wall_s=elapsed,original_found=r['result']['found'],new_found=result['found'],decision_equal=bool(equal),route_max_difference_rad_or_m=max_difference,original_remaining_ticks=v['remaining_ticks'],minimum_required_ticks=min(x['estimated_ticks'] for x in result['attempts']) if 'attempts' in result else result['selected']['estimated_ticks'],result=result,source_sha256=r['source_sha256'],scope='Offline production-source reordering only. Existing time rejection precedes expensive checks. Same solver, candidate order, physical input, timing bounds and accepted route. Current registered candidates unchanged.')
    write(SP/f'{cid}_transport_budget_first_probe.json',out);print({k:v for k,v in out.items() if k!='result'},flush=True)


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
