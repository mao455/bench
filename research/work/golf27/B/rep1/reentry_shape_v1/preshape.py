"""Re-admit the same protected preshape only after a measured new approach."""
import numpy as np
from one_shot_shape import Preshape as Original
from reentry_domain import evaluate
class Preshape(Original):
 def __init__(self):super().__init__();self.reentries=0;self.retreat_peak=None
 def step(self,p,obs,nominal,raw):
  q=dict(zip(p.layout.names,map(float,obs.q)));palm=p.robot.pose(q)[:3,3];partner=p.robot.pose(q,'left_palm_link')[:3,3]
  if self.finished:self.retreat_peak=max(float(palm[2]),self.retreat_peak if self.retreat_peak is not None else float(palm[2]))
  report=evaluate(palm,partner,p.B,self.retreat_peak,self.finished,self.reentries)
  if report['available']:
   self.reentries+=1;Original.__init__(self);self.retreat_peak=None
   p.event('golf27_reentry_shape_rearmed',**report,reason='previous finished state was an ACT-opening event, not confirmed delivery; measured independent approach changes method entry')
  out=super().step(p,obs,nominal,raw)
  if self.finished and self.retreat_peak is None:self.retreat_peak=float(palm[2])
  p._reentry_capture=dict(nominal=np.asarray(nominal).copy(),shaped=np.asarray(out).copy(),report=report,cycle=self.reentries)
  p.event('golf27_reentry_domain',**report,active_cycle=self.reentries,shape_finished=self.finished)
  return out
