"""Offline test of coupled path checks against independent arm/hand phase."""
import itertools,h5py,numpy as np
from b2d.lab.core import LAB,read,write,PROJECT,sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP

from .phase_guard import corner_failures

def main():
 planpath=SP/'phase_probe_plan.json'
 if not planpath.exists():write(planpath,dict(records=read(SP/'measured_geometry_gap_scan.json')['without_command_intersection'],preceding_ticks=50,phases='14nontrivial binary corners of right-arm,right-hand,left-arm,left-hand between current measured q and final current command',negative='coupled path and mixed corners clear; no claim of full tracking envelope',positive='actual coupled path clear but mixed corner intersects before actual onset',data='legal q and issued commands for proposal; measured future collision isolated as offline label'))
 g=Geometry();results=[]
 for spec in read(planpath)['records']:
  r=LAB/'runs'/spec['run'];ep=spec['layout'];layout=read(r/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];onset=spec['first_tick'];rows=[]
  with h5py.File(next((r/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:
   for t in range(max(400,onset-50),onset+1):
    q=f['robot/qpos'][t].astype(float);target=f['action/commanded'][t].astype(float);n=max(3,int(np.ceil(np.max(abs(target-q))/.02))+1);linear=[]
    for u in np.linspace(0,1,n):
     b=g.check(dict(zip(names,map(float,q+u*(target-q)))))['intersections']
     if b:linear=b;break
    corners=corner_failures(g,names,layout['groups'],q,target);rows.append(dict(tick=t,coupled_path_intersections=linear,command_endpoint=g.check(dict(zip(names,map(float,target))))['intersections'],mixed_phase_intersections=corners))
  first=next((v for v in rows if not v['coupled_path_intersections'] and v['mixed_phase_intersections']),None)
  results.append(dict(**spec,first_discriminating_tick=None if first is None else first['tick'],first_discriminating=first,onset_command_endpoint=rows[-1]['command_endpoint'],rows=rows));print(ep,'first',None if first is None else first['tick'],'onset_command',rows[-1]['command_endpoint'],flush=True)
  write(SP/'phase_probe_results.json',dict(plan_sha256=sha(planpath),complete=len(results)==len(read(planpath)['records']),definition_hash=g.definition_hash,rows=results,scope='finite phase corners falsify coupled-path adequacy but do not prove a continuous-time robust envelope or dynamics'))
if __name__=='__main__':main()
