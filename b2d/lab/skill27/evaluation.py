"""Prefix scoring independent of whole-task completeness. Truth stays offline."""
from b2d.lab.solve27.evaluation import audit_run as whole_audit
from b2d.lab.core import *

def prefix_score(events,n,H=360,clearance=None):
    first=events[0]['first_stable_start']; g=first is not None and first+9<360
    base=dict(G360=g,H=H,n=n,Q1='not_evaluated',reason='prefix shorter than H+40')
    if n<H+40:return base
    starts=[e['first_stable_start'] for e in events]
    if first is None or first+9>=H:return dict(base,Q1='fail',reason='No first-ball stable window before H')
    if any(s is not None and s<first for s in starts[1:]):return dict(base,Q1='fail',reason='Wrong first stable order')
    if first in starts[1:]:return dict(base,Q1='unknown',reason='Simultaneous stable entry')
    if clearance is None:return dict(base,Q1='unknown',reason='Release/withdrawal and extended retention require independent geometry audit')
    return dict(base,**clearance)

def audit_run(run):
    whole_audit(run)
    report=read(Path(run)/'audit/summary.json')
    for e in report['episodes']:
        a=e['strict_audit'];e['prefix']=prefix_score(a.get('events',[]),a.get('n',0)) if a.get('events') else dict(Q1='unknown',reason='missing trajectory',G360=None)
    import subprocess
    proc=subprocess.run([str(PROJECT/'.envs/policy/bin/python'),'-m','b2d.lab.skill27.q1',str(run)],cwd=PROJECT,capture_output=True,text=True)
    (Path(run)/'audit/q1_process.log').write_text(proc.stdout+proc.stderr)
    if proc.returncode==0:
        q1={r['episode']:r for r in read(Path(run)/'audit/q1.json')}
        for e in report['episodes']:e['prefix']={k:v for k,v in q1[e['episode']].items() if k!='clearance_mm'}
    else:
        for e in report['episodes']:e['prefix'].update(Q1='unknown',reason='independent geometry audit error; see q1_process.log')
    write(Path(run)/'audit/summary.json',report)
    return report
