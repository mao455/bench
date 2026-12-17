import json,numpy as np
from parent import Policy as Parent
class Policy(Parent):
 def reset(self):
  super().reset();self.serial=getattr(self,'serial',0)+1;self.support=[];self.marked=False
 def modify(self,obs,reference):
  target=super().modify(obs,reference);d=self.visible_record
  if d is not None and not self.marked:
   center,rad,_,gap,u=d;self.support.append(float(center[2]-rad));self.support=self.support[-12:]
   q=dict(zip(self.layout.names,obs.q));tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in range(1,6)]);dist=np.linalg.norm(tips[:3]-center,axis=1);closed=np.mean([reference[self.layout.names.index(f'right_finger{i}_joint1')] for i in (2,3,4)])
   if len(self.support)>=3 and closed>.42 and min(dist)<rad+.065 and max(dist)<rad+.15:
    pred=dict(zip(self.layout.names,reference));pt=np.array([self.robot.pose(pred,f'right_finger{i}_tip_link')[:3,3] for i in range(1,6)]);floor=float(np.median(self.support));x=float(min(pt[:,2])-floor);self.marked=True
    print(json.dumps({'screen_branch':True,'reset_serial':self.serial-1,'tick':self.t,'x_m':x,'radius_m':rad,'uncertainty_m':u,'ray_gap_m':gap,'before_action':True,'rule':'signed native-proposal tip clearance; median split selected without outcome'}),flush=True)
  return target
