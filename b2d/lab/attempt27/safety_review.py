"""Relate real guard decisions to motion and successors, without causal overclaim.
Privileged table/object values are labels here, never controller inputs.
"""
import sys
import numpy as np
from b2d.lab.core import read,write,lines
from b2d.lab.reach27.geometry import events
from .signals import SP,card_source,extract
from .physics_compliance import audit

def review(cid):
 c,r=card_source(cid,'attempt27');x,m=extract(r,c['episodes'][0]);ev=events(r,m['episode']);physical=audit(r,m['episode'])
 surface={e['tick']:e for e in ev if e['skill_event']=='attempt27_surface_contract'}
 finger={e['tick']:e for e in ev if e['skill_event']=='attempt27_joint_interior_contract'}
 height=m['sample']['spatial']['table_height']['height_offset_m'];true_clear=x['finger_min'][:,:,2]-height
 changed=[];calibration=[];onsets=[]
 for t,e in surface.items():
  if 'plane' in e:
   plane=e['plane'];calibration.append(dict(tick=t,age=e.get('plane_age_ticks'),error_mm=1000*(plane[2]-(height+.75)),observed=e.get('observation_sufficient'),prediction=e.get('static_model_prediction',False)))
 for label,records in [('support',surface),('finger',finger)]:
  for t,e in records.items():
   if not e.get('changed'):continue
   end=min(t+15,m['n']-1);changed.append(dict(tick=t,method=label,decision=e.get('decision_after_protection',e.get('decision')),post_protection_allow=e.get('post_protection_allow'),nominal_clearance_m=e.get('nominal_clearance_m'),final_clearance_m=e.get('final_clearance_m'),actual_clearance_m=true_clear[t].tolist(),actual_clearance_after15_m=true_clear[end].tolist(),palm_displacement15_m=(x['palm'][end,:,:3,3]-x['palm'][t,:,:3,3]).tolist(),object_displacement15_m=(x['C'][end]-x['C'][t]).tolist(),remaining_ticks=1190-t))
 for j in physical.get('joints',[]):
  for band,spans in [('numerical',j['outside_spans']),('diagnostic',j['diagnostic_spans'])]:
   if not spans:continue
   t=spans[0][0]//3;previous=[k for k in surface if k<=t];e=surface[max(previous)] if previous else {}
   onsets.append(dict(joint=j['joint'],band=band,step=spans[0][0],tick=t,peak_rad=j['peak_excess_rad'],total_outside_seconds=j['total_outside_seconds'],actual_clearance_m=true_clear[t].tolist(),last_surface_tick=e.get('tick'),model_age=e.get('plane_age_ticks'),model_available=e.get('observation_sufficient'),model_clearance_m=e.get('final_clearance_m'),surface_decision=e.get('decision_after_protection',e.get('decision')),finger_decision=finger.get(t,{}).get('decision_after_protection')))
 scan=read(SP/'new_scans'/f'{cid}.json') if (SP/'new_scans'/f'{cid}.json').exists() else {}
 out=dict(card=cid,run=r.name,layout=m['episode'],n=m['n'],surface_report_frames=len(surface),finger_report_frames=len(finger),changed_frames={k:sum(v['method']==k for v in changed) for k in ['support','finger']},first_changed={k:next((v for v in changed if v['method']==k),None) for k in ['support','finger']},post_protection_rejected_frames=sum(e.get('post_protection_allow') is False for e in surface.values()),static_prediction_frames=sum(e.get('static_model_prediction',False) for e in surface.values()),static_changed_frames=sum(e.get('static_model_prediction',False) and e.get('changed',False) for e in surface.values()),nominal_measured_below_table_frames=(true_clear<0).sum(0).tolist(),calibration=dict(frames=len(calibration),maximum_error_mm=max((abs(v['error_mm']) for v in calibration),default=None),over8mm_frames=sum(abs(v['error_mm'])>8 for v in calibration)),onsets=onsets,physical60=dict(status=physical['status'],maximum_excess_rad=physical.get('max_excess_rad')),physical_attempts=scan.get('physical_attribution',{}).get('stages'),score=next((s for s in lines(SP/'results.jsonl') if s['card_id']==cid),None),changed=changed,scope='within-run actual modified command and measured continuation; independent layout pairs need prefix review; nominal bounds and offline table label do not establish physical contact forces',conclusion='No first-try or causal delivery benefit inferred from changed frames alone')
 write(SP/f'{cid}_safety_execution_review.json',out)
 print(cid,{k:out[k] for k in ['surface_report_frames','changed_frames','post_protection_rejected_frames','static_prediction_frames','static_changed_frames','calibration','physical60']},flush=True)
 return out
if __name__=='__main__':
 for cid in sys.argv[1:]:review(cid)
