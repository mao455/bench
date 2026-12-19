"""Refresh all cached object motion, preserving previous frozen evidence files."""
import numpy as np
from b2d.lab.core import read,write,sha
from .state import SP,mutex
from .problems import select_problem
from .container_motion import detect

def main():
 with mutex():
  before=sha(SP/'problem_evidence.json');records=read(SP/'problem_evidence.json');changed=[];unknown=[]
  for r in records:
   file=SP/'signals'/f'{r["run"]}_{r.get("layout")}.npz'
   if not file.exists():unknown.append(dict(run=r['run'],layout=r.get('layout')));continue
   old=[e for e in r.get('events',[]) if e.get('kind')=='container_motion']
   with np.load(file) as data:new=detect(data['box'],data['boxrot'])
   r['events']=[e for e in r.get('events',[]) if e.get('kind')!='container_motion']+([] if new is None else [new])
   if new is not None and (not old or new['first_tick']<old[0].get('first_tick',10**9)):changed.append(dict(run=r['run'],layout=r.get('layout'),previous=old,new=new))
  write(SP/'problem_evidence.json',records);write(SP/'latest_problem_ranking.json',select_problem(records));out=dict(previous_evidence_sha256=before,records=len(records),updated=len(records)-len(unknown),unknown=unknown,new_or_earlier_events=changed,scope='adds pure vertical motion and rotation/yaw to the old horizontal/tilt screen; never converts movement into a bad-action or box-must-stay-level objective')
  write(SP/'container_motion_scope_revision.json',out)
 print('container coverage',out['updated'],'unknown',len(unknown),'new_or_earlier',len(changed))
if __name__=='__main__':main()
