"""Bounded replacement of an unconfirmed initial visual hypothesis.
This never applies to approach, grasp, held objects, or established tracks.
"""
import numpy as np

class AcquisitionRecovery:
 def __init__(self):
  self.samples=[];self.replacements=0;self.last_tick=None
 def needed(self,mode,now,last_visible,center,remaining):
  return mode=='observe' and center is not None and last_visible is not None and now-last_visible>10 and remaining>=360 and self.replacements<2
 def step(self,mode,now,last_visible,center,remaining,proposal):
  report=dict(eligible=self.needed(mode,now,last_visible,center,remaining),changed=False,replacements=self.replacements,observation_age=None if last_visible is None else now-last_visible,decision='retain_parent_acquisition',physical_feasibility='unknown',identity='unconfirmed_initial_hypothesis',allowed_side_effects='replace unconfirmed search anchor only; original3fresh-confirmation and full path checks still apply',minimum_remaining_ticks=360)
  if not report['eligible']:
   self.samples=[];self.last_tick=None;return None,report
  if proposal is None:
   self.samples=[];self.last_tick=now;report['decision']='bounded_broad_reobserve';return None,report
  p=np.asarray(proposal['center'],float)
  if p.shape!=(3,) or not np.isfinite(p).all():
   self.samples=[];report['decision']='reject_nonfinite_hypothesis';return None,report
  contiguous=self.last_tick is None or now-self.last_tick==1
  consistent=not self.samples or np.max(np.linalg.norm(np.asarray(self.samples)-p,axis=1))<=.025
  self.samples=(self.samples+[p.copy()])[-3:] if contiguous and consistent else [p.copy()]
  self.last_tick=now;report.update(decision='confirm_new_initial_hypothesis',consistent_frames=len(self.samples),new_center=p.tolist(),displacement_m=float(np.linalg.norm(p-np.asarray(center))))
  if len(self.samples)<3:return None,report
  if report['displacement_m']<=.025:
   report['decision']='same_hypothesis_no_replacement';return None,report
  self.replacements+=1;self.samples=[]
  report.update(changed=True,replacements=self.replacements,decision='replace_unconfirmed_search_anchor',why_next_can_differ='three consecutive current broad-search observations support a different initial center; prior never achieved initial confirmation')
  return proposal,report
