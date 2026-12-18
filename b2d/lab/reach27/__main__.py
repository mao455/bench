"""Read-only status/next; idempotent resume; all new attempts must register first."""
import argparse,json
from b2d.lab.core import read
from .state import status,next_action,preregister,seal,unfinished,SP,LAB,live_pids,render

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['status','next','register','run','harvest','resume','monitor','seal','cancel']);p.add_argument('value',nargs='?');p.add_argument('--regression',default='');p.add_argument('--reason',default='');a=p.parse_args()
    if a.command=='status':r=status()
    elif a.command=='next':r=next_action()
    elif a.command=='register':r=preregister(read(a.value))
    elif a.command=='seal':r=seal(a.value,a.regression)
    elif a.command=='cancel':
        from .disposition import cancel_reserved
        r=cancel_reserved(a.value,a.reason)
    elif a.command=='harvest':
        from .review import harvest
        r=harvest(a.value)
    elif a.command in ('run','monitor'):
        from .runner import execute,monitor
        r=(execute if a.command=='run' else monitor)(a.value)
    else:
        from .runner import execute,monitor
        from .review import harvest
        r=[]
        for c in unfinished():
            run=LAB/'runs'/c['run_id']
            if run.exists() and live_pids(run):r.append(monitor(c['id']));break
            r.append(harvest(c['id']) if run.exists() else execute(c['id']))
        if not r:r=next_action()
        render()
    print(json.dumps(r,ensure_ascii=False,default=str),flush=True)
if __name__=='__main__':main()
