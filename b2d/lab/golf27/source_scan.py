"""Find precontact source contradictions from all recorded stages that expose proposals."""
import importlib.util,numpy as np
from b2d.lab.core import *
from b2d.lab.reach27.geometry import events,Geometry
from .state import SP

def scan(cid,geometry=None):
 p=PROJECT/'research/work/golf27/B/rep1/precontact_source_v1/source_domain.py';spec=importlib.util.spec_from_file_location('audited_source_domain',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);g=geometry or Geometry();c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};B=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);found=[];checked=0;unknown=0
 for e in events(run,c['episodes'][0]):
  if e['skill_event']!='attempt27_supported_source':continue
  row=layers.get(e['tick']);cal=e.get('calibration',{});proposals=e.get('observations',[])
  if row is None or not proposals or not cal.get('available'):unknown+=1;continue
  state=row['legal_controller_state_before_observe'];previous=state.get('C');radius=state.get('radius')
  if previous is None or radius is None:unknown+=1;continue
  primary=dict(center=np.array(proposals[0]['center_m']),source=proposals[0].get('source'),fill=0.)
  alternatives=[dict(center=np.array(v['center_m']),source=v.get('source'),fill=0.) for v in proposals[1:]]
  if e.get('changed'):
   selected=e.get('selected_center_m');primary=None if selected is None else dict(center=np.array(selected),source=e.get('selected_source'),fill=0.)
  gap=m.hand_gap(g,row['names'],row['q'],previous,radius);_,report=m.choose(primary,alternatives,np.array(cal['plane_corrected']),e.get('plane_age_ticks'),np.array(previous),radius,gap,B,T);checked+=1
  if report['changed']:found.append(dict(tick=e['tick'],**report))
 out=dict(card=cid,checked=checked,unknown_or_missing=unknown,contradictions=found,first_tick=None if not found else found[0]['tick'],shared_runtime_function_sha256=sha(p),scope='conditional physical-source model, not true object/force input; missing alternatives confidence cannot certify best replacement')
 dest=SP/'anomalies'/f'{cid}_source_domain.json'
 if dest.exists() and read(dest)!=out:raise LabError('Source-domain evidence drift')
 if not dest.exists():write(dest,out)
 return out
if __name__=='__main__':
 import sys
 g=Geometry()
 for cid in sys.argv[1:]:
  r=scan(cid,g);print(cid,r['checked'],r['unknown_or_missing'],len(r['contradictions']),r['first_tick'])
