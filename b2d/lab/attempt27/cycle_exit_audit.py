"""Trace an unverified observer handoff across all available matching controllers."""
from b2d.lab.core import LAB,read,write
from b2d.lab.reach27.geometry import events
from .signals import SP,extract
import numpy as np

def main():
 records=read(SP/'problem_evidence.json');out=[]
 for row in records:
  if row.get('study') not in ['choice27','reach27','attempt27']:continue
  run=LAB/'runs'/row['run']
  if not (run/'policy.log').exists():continue
  ev=events(run,row['layout']);done=next((e for e in ev if e['skill_event']=='golf_lateral_prospective' and e['first_low_cycle_finished']),None)
  if done is None:continue
  try:x,m=extract(run,row['layout'])
  except Exception:continue
  t=done['tick']
  if t>=m['n']:continue
  # Target position and grasp status are independently audited, not used online.
  lift=float(x['C'][t,1,2]-x['C'][min(399,t),1,2]);gap=float(x['gap'][t,1].min())
  if lift<.02 and gap>.03:
   e=dict(kind='completion_without_object_progress',first_tick=t,measured_lift_m=lift,hand_surface_gap_lower_bound_m=gap,decision='visual correction disabled by hand-ascent rule',lost_delivery=not any(s['object']==1 and s.get('strict_delivery_tick') is not None for s in row.get('stages',[])))
   row['events'].append(e);out.append(dict(run=row['run'],layout=row['layout'],event=e))
 write(SP/'unverified_cycle_exit_full_scan.json',out);write(SP/'problem_evidence.json',records);print('unverified observer exits',len(out),'layouts',len({r['layout'] for r in out}))
if __name__=='__main__':main()
