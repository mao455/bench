import argparse,json,sys
from .state import init,budget_check
from .runner import execute
from b2d.lab.core import *
p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
sub.add_parser('init');sub.add_parser('status')
r=sub.add_parser('run');r.add_argument('--name',default='solve27');r.add_argument('--task',default='27');r.add_argument('--policy',choices=['act','candidate'],required=True);r.add_argument('--candidate',type=Path);r.add_argument('--split',choices=['preflight','p0','probe','paired','validation','train'],required=True);r.add_argument('--start-episode',type=int,required=True);r.add_argument('--episodes',type=int,default=1);r.add_argument('--steps',type=int);r.add_argument('--parent');r.add_argument('--dry-run',action='store_true');r.add_argument('--no-video',action='store_true')
a=p.parse_args()
if a.command=='init':result=init()
elif a.command=='status':result={'study':read(study_path('solve27')/'study.json'),'state':read(study_path('solve27')/'state.json'),'budget':budget_check('solve27','probe',0,0)}
else:
    result=execute(study=a.name,task=a.task,policy=a.policy,candidate=a.candidate,split=a.split,start=a.start_episode,episodes=a.episodes,steps=a.steps,parent=a.parent,dry_run=a.dry_run,video=not a.no_video)
print(json.dumps(result,ensure_ascii=False,indent=2))
if result.get('state')=='failed':sys.exit(2)
