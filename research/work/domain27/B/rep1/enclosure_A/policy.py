"""Historical controller, observation-only instrumentation; no added action rule."""
import json,numpy as np
from base import Policy as Base
class Policy(Base):
 def reset(self):
  super().reset();self.visible_record=None;self.prev_visible=None;self.last_visible=None;self.last_center=None;self.velocity=None;self.branch_event=False
 def locate(self,obs,q):
  d=super().locate(obs,q);self.visible_record=d
  if d is not None:
   center,radius,_,gap,u=d
   if self.last_visible is not None:
    dt=(self.t-self.last_visible)/20.;self.velocity=(center-self.last_center)/dt
   self.prev_visible=(self.last_visible,self.last_center);self.last_visible=self.t;self.last_center=center.copy()
  return d
 def modify(self,obs,reference):
  target=super().modify(obs,reference);q=dict(zip(self.layout.names,obs.q));P=self.robot.pose(q);d=self.visible_record
  self.branch_event=bool(np.max(np.abs(target-reference))>1e-5)
  rec={'domain_tick':self.t,'before_action':True,'method':'A','raw':self.raw_proposal.tolist(),'bounded_reference':reference.tolist(),'command':target.tolist(),'q':obs.q.tolist(),'visible':d is not None,'lost':self.lost,'palm':P.tolist(),'center':None if d is None else d[0].tolist(),'radius':self.radius,'uncertainty':None if d is None else d[4],'last_visible':self.last_visible,'last_center':None if self.last_center is None else self.last_center.tolist(),'velocity':None if self.velocity is None else self.velocity.tolist(),'changed':self.branch_event,'sphere_local':None if self.sphere_local is None else self.sphere_local.tolist()}
  self.domain_trace=rec;print(json.dumps(rec),flush=True);return target
