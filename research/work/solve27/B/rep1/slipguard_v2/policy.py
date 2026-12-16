"""RGB slip response on top of measured-resistance wrist relief.
No episode-time trigger. Visible target motion and measured wrist rise trigger a
bounded interruption of transport and distal/thumb opposition. Color is a prior
from development RGB, not object truth. Unknown detections do not trigger.
"""
import json,cv2,numpy as np
from relief import Policy as Relief
class Policy(Relief):
 def reset(self):
  super().reset();self.centroid=None;self.last_palm=None;self.visible_close=0;self.slip_count=0;self.guard=0;self.grip=None
 def detect(self,image):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([8,125,90]),np.array([38,255,255]));mask[:100]=0;mask[420:]=0
  count,labels,stats,cent=cv2.connectedComponentsWithStats(mask);candidates=[]
  for s,c in zip(stats[1:],cent[1:]):
   if not (900<s[4]<18000 and 180<c[0]<430 and .4<s[2]/max(s[3],1)<2.2):continue
   score=float(s[4]) if self.centroid is None else -float(np.linalg.norm(c-self.centroid))
   if self.centroid is None or np.linalg.norm(c-self.centroid)<90:candidates.append((score,c,int(s[4])))
  return max(candidates,key=lambda x:x[0])[1:] if candidates else None
 def act(self,obs):
  action=super().act(obs)[0];current=self.detect(obs.rgb['cam_wrist_right']);q=dict(zip(self.layout.names,obs.q));palm=self.robot.pose(q)[:3,3]
  ids=[self.layout.names.index(n) for n in self.layout.groups['right_hand']]
  arm=[self.layout.names.index(n) for n in self.layout.groups['right_arm']]
  if current is not None:
   center,area=current;dy=0. if self.centroid is None else float(center[1]-self.centroid[1]);rise=0. if self.last_palm is None else float(palm[2]-self.last_palm[2]);near=120<center[1]<290 and area>1800
   self.visible_close=self.visible_close+1 if near else 0
   risk=self.visible_close>=5 and dy>2.0 and rise>.0005
   self.slip_count=self.slip_count+1 if risk else max(0,self.slip_count-1)
   if risk and self.slip_count>=2 and self.guard==0:
    self.slip_count=0;self.guard=12;self.grip=self.last_target.copy();print(json.dumps({'slip_guard_trigger':self.t,'centroid':center.tolist(),'dy_px':dy,'palm_rise_m':rise,'prediction':'stabilize visible target over next12ticks','known_before_intervention':True}),flush=True)
   self.centroid=center.copy()
  else:self.centroid=None;self.visible_close=0;self.slip_count=0
  if self.guard:
   # Pause the arm while grasp changes; use legal commands, not measured hard-stop overshoot.
   action[arm]=self.grip[arm]
   for finger in range(1,6):
    for joint in (3,4):
     name=f'right_finger{finger}_joint{joint}';i=self.layout.names.index(name)
     # Feasible endpoint is an interior fraction of runtime joint limits.
     goal=self.layout.lower[i]+(.58 if joint==3 else .50)*(self.layout.upper[i]-self.layout.lower[i])
     action[i]=self.last_target[i]+.10*(goal-self.last_target[i])
   self.guard-=1
  self.last_palm=palm.copy()
  return self.layout.pack(self.layout.unpack(action))[None,:]
