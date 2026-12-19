"""Reconstruct the executed final phase gate, not a self-reported change flag."""
import sys,numpy as np
from types import SimpleNamespace
from b2d.lab.core import LAB,read,write,lines,sha,PROJECT
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES
from .phase_guard import select

def main(cid):
 c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));g=Geometry();ev=events(r,ep);phase={e['tick']:e for e in ev if e['skill_event']=='attempt27_phase_contract'};surface={e['tick']:e for e in ev if e['skill_event']=='attempt27_surface_contract'}
 sys.path.insert(0,str(CANDIDATES/'consensus_surface_v1'));from surface_guard import SurfaceGuard
 guard=SurfaceGuard();p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=g));rows=[]
 for row in lines(r/'audit/attempt27_layers.jsonl'):
  t=row['tick']
  if t not in phase:continue
  source=[z for z in row['layers'] if z['layer']=='phase_parent.Policy']
  if len(source)!=1:raise ValueError('Missing or ambiguous actual pre-phase command')
  nominal=np.asarray(source[0]['command']);q=np.asarray(row['q']);last=np.asarray(row['last_command']);e=surface.get(t,{});check=None
  if e.get('observation_sufficient') and e.get('plane') is not None:
   plane=np.asarray(e['plane']);minimum=np.minimum(guard.clearance(p,nominal,plane),guard.margin);check=lambda trial:bool(np.all(np.asarray(guard.clearance(p,trial,plane))>=minimum-1e-6))
  command,prediction=select(layout,g,q,last,nominal,check);issued=np.asarray(row['issued']);error=float(np.max(abs(command-issued)));difference=float(np.max(abs(nominal-issued)))
  rows.append(dict(tick=t,reconstruction_error_rad=error,actual_difference_rad=difference,decision=prediction['decision'],reported_changed=phase[t]['changed'],changed=difference>1e-7))
 changed=[v['tick'] for v in rows if v['changed']];out=dict(card=cid,rows=rows,frames=len(rows),actual_new_command_frames=len(changed),changed_ticks=changed,first_tick=changed[0] if changed else None,maximum_candidate_reconstruction_error_rad=max((v['reconstruction_error_rad'] for v in rows),default=None),phase_function_sha256=sha(PROJECT/'b2d/lab/attempt27/phase_guard.py'),ACT_calls=0,scope='actual pre-gate layer, issued command, legal q/history and logged legal support; same gate function; complete available actual execution, not a counterfactual trajectory')
 write(SP/f'{cid}_phase_actual_attribution.json',out);print(cid,{k:v for k,v in out.items() if k not in ['rows','changed_ticks']},flush=True)
if __name__=='__main__':main(sys.argv[1])
