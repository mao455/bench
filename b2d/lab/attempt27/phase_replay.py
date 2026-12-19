"""Identical final-boundary function, logged legal q/commands, stop at first fork."""
import sys,h5py,numpy as np
from types import SimpleNamespace
from b2d.lab.core import LAB,read,write,PROJECT
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES,candidate_hash
from .phase_guard import select

def main(run,ep):
 r=LAB/'runs'/run;ep=int(ep);layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));g=Geometry();rows=[]
 sys.path.insert(0,str(CANDIDATES/'consensus_surface_v1'));from surface_guard import SurfaceGuard
 guard=SurfaceGuard();p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=g));ev=events(r,ep);surface={e['tick']:e for e in ev if e['skill_event']=='attempt27_surface_contract'};active={e['tick'] for e in ev if e['skill_event']=='ACT_measured_reference_choice' and e.get('selected') is not None}
 with h5py.File(next((r/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:
  for t in sorted(active):
   if t<400:continue
   q=f['robot/qpos'][t].astype(float);last=f['action/commanded'][t-1].astype(float);nominal=f['action/commanded'][t].astype(float);e=surface.get(t,{});check=None
   if e.get('observation_sufficient') and e.get('plane') is not None:
    plane=np.array(e['plane']);minimum=np.minimum(guard.clearance(p,nominal,plane),guard.margin);check=lambda trial:bool(np.all(np.asarray(guard.clearance(p,trial,plane))>=minimum-1e-6))
   target,report=select(layout,g,q,last,nominal,check);delta=float(np.max(abs(target-nominal)));rows.append(dict(tick=t,difference_rad=delta,report=report))
   if delta>1e-7:break
 result=dict(run=run,layout=ep,candidate_hash=candidate_hash(CANDIDATES/'phase_reference_v1'),legal_inputs_only=True,ACT_calls=0,actual_offline_command_divergence=bool(rows and rows[-1]['difference_rad']>1e-7),first_tick=None if not rows or rows[-1]['difference_rad']<=1e-7 else rows[-1]['tick'],rows=rows,scope='same final-boundary function on actual final parent command, measured q, prior issued command and logged legal support model; no child trajectory, no future or truth input')
 if result['actual_offline_command_divergence']:result.update(parent_command=nominal.tolist(),candidate_command=target.tolist(),q=q.tolist(),last_command=last.tolist())
 write(SP/f'phase_reference_v1_{run}_{ep}_divergence.json',result);print(run,ep,result['first_tick'],None if not rows else rows[-1]['difference_rad'],flush=True)
if __name__=='__main__':main(*sys.argv[1:])
