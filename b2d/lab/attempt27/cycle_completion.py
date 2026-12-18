"""A hand rising does not prove its intended object rose; legal visual history only."""
import numpy as np
class CycleCompletion:
 def __init__(self):self.support_center=None;self.last_center=None;self.history=[];self.held=False;self.delivered=0
 def update(self,tick,supported,current,palm,box):
  if self.support_center is None and supported is not None and 0<=tick-int(supported.get('observed_tick',tick))<=10:
   self.support_center=np.asarray(supported['center']).copy();self.last_center=self.support_center.copy()
  accepted=False
  if current is not None and self.support_center is not None:
   C=np.asarray(current['center']);identity=self.last_center is not None and np.linalg.norm(C-self.last_center)<.08
   if identity:
    local=palm[:3,:3].T@(C-palm[:3,3]);self.history.append((tick,C.copy(),local));self.history=self.history[-10:];self.last_center=C.copy();accepted=True
    recent=len(self.history)==10 and self.history[-1][0]-self.history[0][0]<=12
    stable=recent and np.max(np.linalg.norm(np.array([r[2] for r in self.history])-np.mean([r[2] for r in self.history],axis=0),axis=1))<.015
    risen=recent and min(r[1][2] for r in self.history)>self.support_center[2]+.03
    self.held=bool(stable and risen)
    in_box=box is not None and np.linalg.norm(C[:2]-np.asarray(box)[:2])<.12 and np.asarray(box)[2]-.15<C[2]<np.asarray(box)[2]+.04
    self.delivered=self.delivered+1 if in_box else 0
  if self.history and tick-self.history[-1][0]>10:self.history=[];self.held=False
  return dict(confirmed_held_or_delivered=bool(self.held or self.delivered>=5),current_visual_accepted=accepted,history_frames=len(self.history),supported_center_m=None if self.support_center is None else self.support_center.tolist(),last_visual_center_m=None if self.last_center is None else self.last_center.tolist(),held=self.held,delivered_confirmations=self.delivered,reason='observed_object_progress' if self.held or self.delivered>=5 else 'hand_motion_alone_does_not_verify_object_progress')
