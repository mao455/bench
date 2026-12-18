"""Track observation/target versions and source continuity, independent of object IDs."""
import numpy as np
from .contracts import Observation,Target,closure

class SourceContract:
 def __init__(self,center=None,tick=None,source='inherited'):
  self.accepted=None if center is None else Observation(tuple(center),int(tick),'visual_track','base',0,source,.015)
  self.version=0;self.conflict=False;self.pending=[];self.target=None;self.wait=0;self.replanned=False
 def update(self,now,center,observed_tick,source):
  center=np.asarray(center,float);old=self.accepted;innovation=None if old is None else float(np.linalg.norm(center-old.center));switched=old is not None and old.source!=source
  if old is not None and innovation>.045:
   self.conflict=True;self.pending.append((int(observed_tick),center.copy(),source));self.pending=self.pending[-3:]
   coherent=len(self.pending)==3 and len({v[0] for v in self.pending})==3 and max(np.linalg.norm(v[1]-center) for v in self.pending)<.015 and all(0<=now-v[0]<=10 for v in self.pending)
   if not coherent:return dict(accepted=False,replan=False,reason='fresh_source_conflict' if now-old.tick<=10 else 'discontinuous_reacquisition_unconfirmed',innovation_m=innovation)
   # A new stable location creates a new target; never use old wrist arrival
   # as permission to close at the new center.
   self.replanned=True;self.target=None
  elif self.conflict:
   if old is not None and innovation<=.015 and 0<=now-observed_tick<=10:self.conflict=False;self.pending=[]
   else:return dict(accepted=False,replan=False,reason='unresolved_identity_continuity')
  self.version+=1;self.accepted=Observation(tuple(center),int(observed_tick),'visual_track','base',self.version,source,.015);self.conflict=False
  return dict(accepted=True,replan=bool(self.replanned),reason='continuous_source' if switched else 'same_source_update',innovation_m=innovation)
 def bind(self):
  if self.accepted is not None:
   a=self.accepted;self.target=Target(a.center,a.identity,a.frame,a.version);self.replanned=False
 def check(self,now,remaining):
  from dataclasses import replace
  a=self.accepted
  if a is not None and self.conflict:a=replace(a,conflicting=True)
  if self.target is None:return dict(allow=False,decision='replan',reasons=['target_not_bound_to_observation_version'])
  return closure(now,a,self.target,remaining)
