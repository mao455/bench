"""One legal-signal decision for replay and runtime preparation cancellation."""
import numpy as np

class PreparationContinuation:
 def __init__(self):self.history=[];self.canceled=False
 def observe(self,tick,started,closed_seen,releasing,center,age,anchor,remaining):
  report=dict(cancel=False,decision='retain_parent_preparation',observation_sufficient=False,physical_feasibility='unproven_without_contact',method_domain='unknown',remaining_ticks=remaining)
  if self.canceled or not started or closed_seen or releasing or remaining<40:
   self.history=[];return report
  if center is None or age is None or not 0<=age<=10 or anchor is None:
   self.history=[];report['decision']='retain_parent_observation_unknown';return report
  C=np.asarray(center,float);A=np.asarray(anchor,float)
  if C.shape!=(3,) or A.shape!=(3,) or not np.isfinite(np.r_[C,A]).all():
   self.history=[];return report
  distance=float(np.linalg.norm(A-C));consistent=not self.history or (tick-self.history[-1][0]==1 and max(np.linalg.norm(C-h[1]) for h in self.history)<=.025)
  if not consistent:self.history=[]
  self.history.append((tick,C.copy(),distance));self.history=self.history[-100:]
  report.update(observation_sufficient=True,window_samples=len(self.history),capture_anchor_distance_m=distance,minimum_distance_m=min(h[2] for h in self.history),method_domain='observed_preparation_progress',uncertainty_scope='sphere identity remains visual hypothesis;100mm excludes nominal capture region with combined radius/local-anchor/visual allowance, not force proof')
  if len(self.history)<100:return report
  progress=self.history[0][2]-min(h[2] for h in self.history)
  report.update(approach_progress_m=progress,observed_center_spread_m=max(float(np.linalg.norm(C-h[1])) for h in self.history),window_ticks=[self.history[0][0],tick])
  if min(h[2] for h in self.history)>.10 and progress<.02:
   self.canceled=True;report.update(cancel=True,decision='return_distal_ownership_to_ACT',reason='preparation never entered nominal capture region, no20mm approach progress for100ticks, no parent closure excursion; same preparation has no observed progress',exit='original bounded distal release and path check; no extra ACT query',expected_change='remove persistent imposed distal posture and test whether current ACT proposal resumes approach',allowed_side_effects='finger target returns toward existing ACT proposal at inherited0.06rad slew, original arm ownership and guards unchanged')
  return report
