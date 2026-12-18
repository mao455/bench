"""Return distal ownership after observed failure of the preparation approach."""
import numpy as np
from preshape_impl import Preshape as Parent
from b2d.lab.attempt27.preparation import PreparationContinuation
class Preshape(Parent):
 def __init__(self):super().__init__();self.continuation=PreparationContinuation()
 def step(self,p,obs,nominal,raw):
  if self.finished:return super().step(p,obs,nominal,raw)
  names=p.layout.names;tick=p.t-1;P=p.robot.pose(dict(zip(names,map(float,obs.q))));anchor=P[:3,:3]@p.golf_local+P[:3,3]
  d=None if p.golf_done else p.golf_observer.memory.select(tick,anchor)
  prox=[names.index(f'right_finger{k}_joint1') for k in range(2,6)];mean=float(np.mean(raw[prox]));closed=self.closed_seen or (self.started and max(self.peak,mean)>=self.initial+.15)
  report=self.continuation.observe(tick,self.started,closed,self.releasing,None if d is None else d['center'],None if d is None else d['age_ticks'],anchor,1190-tick)
  if report['cancel']:self.releasing=True
  p.event('attempt27_preparation_contract',**report)
  return super().step(p,obs,nominal,raw)
