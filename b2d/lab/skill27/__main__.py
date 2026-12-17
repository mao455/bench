"""Recovery: continue skill27; read START_HERE.md and NOW.md first."""
import argparse
from b2d.lab.core import *
from .state import init,SP
from .tree import render,preregister

def main():
    p=argparse.ArgumentParser();p.add_argument('command',nargs='?',default='status',choices=['status','next','register','run']);p.add_argument('value',nargs='?');p.add_argument('--json',action='store_true');a=p.parse_args();init()
    if a.command in ('status','next'):
        if a.json:print(json.dumps(read(SP/'state.json'),ensure_ascii=False))
        else:print(render());print('恢复口令：继续 skill27。先读 docs/research/skill27/START_HERE.md 与 runs/lab/studies/skill27/NOW.md。')
    elif a.command=='register':print(json.dumps(preregister(read(a.value)),ensure_ascii=False))
    elif a.command=='run':
        cards=lines(SP/'experiments.jsonl');c=next(v for v in cards if v['id']==a.value)
        done=[r for r in lines(SP/'results.jsonl') if r['card_id']==c['id']]
        if done:print(json.dumps({'already_finished':done[-1]['run_id']}));return
        active=[r for r in entities('run') if r['metadata'].get('study')=='skill27' and r['state'] in ('running','starting')]
        if active:raise LabError('Recover existing run before launching another: '+active[-1]['id'])
        print(render(),flush=True)
        from .runner import execute
        result=execute(study='skill27',policy='candidate' if c['candidate'] else 'act',candidate=Path(c['candidate']) if c['candidate'] else None,split=c['split'],start=c['episodes'][0],episodes=len(c['episodes']),steps=c['steps'] if c['steps']<1190 else None,parent=c.get('parent'))
        print(json.dumps({'run_id':result['run_id'],'state':result['state'],'error':result.get('error')}),flush=True);render()
if __name__=='__main__':main()
