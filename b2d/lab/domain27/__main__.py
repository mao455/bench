import argparse,json,sys
from pathlib import Path
from .state import init,budget_check
from .runner import execute
from . import tree
p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
for cmd in ('init','status','render','next'):sub.add_parser(cmd)
for cmd in ('node','register','select'):
 s=sub.add_parser(cmd);s.add_argument('file',type=Path)
r=sub.add_parser('run');r.add_argument('--policy',choices=['act','candidate'],required=True);r.add_argument('--candidate',type=Path);r.add_argument('--split',choices=['p0','probe','paired','validation','preflight','train'],required=True);r.add_argument('--start-episode',type=int,required=True);r.add_argument('--episodes',type=int,default=1);r.add_argument('--steps',type=int);r.add_argument('--parent');r.add_argument('--dry-run',action='store_true')
a=p.parse_args()
if a.command=='init':result=init()
elif a.command in ('status','next'):result=tree.next_step()
elif a.command=='render':tree.render();result={'rendered':True}
elif a.command=='node':tree.add_node(json.loads(a.file.read_text()));result={'added':True}
elif a.command=='register':result=tree.preregister(json.loads(a.file.read_text()))
elif a.command=='select':result=tree.select_boundary(**json.loads(a.file.read_text()))
else:result=execute(study='domain27',task='27',policy=a.policy,candidate=a.candidate,split=a.split,start=a.start_episode,episodes=a.episodes,steps=a.steps,parent=a.parent,dry_run=a.dry_run)
print(json.dumps(result,ensure_ascii=False,indent=2))
if result and result.get('state')=='failed':sys.exit(2)
