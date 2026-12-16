"""Observation-gated opposition before ascent; ACT supplies the task sequence.
A wrist-visible orange object and finger tracking asymmetry request a bounded
pause. This is a test of timing/coordination, not a contact detector claim.
"""
from pathlib import Path
import json,cv2,numpy as np
from scipy.optimize import lsq_linear
from b2d.lab.act_adapter import OfficialACT
from robot import Robot
class Policy(OfficialACT):
 def __init__(self,layout=None):
  super().__init__(layout);self.robot=Robot(Path.cwd().parent/'dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
 def reset(self):
  super().reset();self.pause=0;self.anchor=None;self.cooldown=0;self.previous_height=None;self.last_features=None
 @staticmethod
 def visible(image):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([8,125,90]),np.array([38,255,255]));mask[:100]=0;mask[390:]=0
  n,lab,stats,centers=cv2.connectedComponentsWithStats(mask)
  return any(900<s[4]<18000 and 180<c[0]<440 and 120<c[1]<330 for s,c in zip(stats[1:],centers[1:]))
 def govern(self,obs,target):
  arm=[self.layout.names.index(n) for n in self.layout.groups['right_arm']]
  fingers=[self.layout.names.index(f'right_finger{i}_joint1') for i in range(2,6)]
  thumb=self.layout.names.index('right_finger1_joint1')
  current=self.robot.pose(dict(zip(self.layout.names,obs.q)))
  intended=self.robot.pose(dict(zip(self.layout.names,target)))
  rise=0. if self.previous_height is None else current[2,3]-self.previous_height
  lag=float(np.median(self.last_target[fingers]-obs.q[fingers]));opposition=float(self.last_target[thumb]-obs.q[thumb]);close=float(np.mean(target[fingers]));seen=self.visible(obs.rgb['cam_wrist_right'])
  trigger=seen and close>.75 and lag>.35 and opposition<.10 and (rise>.0005 or intended[2,3]-current[2,3]>.01)
  if self.cooldown:self.cooldown-=1
  if trigger and not self.pause and not self.cooldown:
   self.pause=24;self.anchor=self.last_target[arm].copy()
   print(json.dumps({'opposition_pause':self.t,'lag_rad':lag,'thumb_residual_rad':opposition,'prediction':'increase opposing finger engagement within24 decisions','before_action':True}),flush=True)
  if self.pause:
   if opposition>.15 or lag<.20 or not seen:
    self.pause=0;self.cooldown=40;print(json.dumps({'opposition_release':self.t,'lag_rad':lag,'thumb_residual_rad':opposition,'visible':seen}),flush=True)
   else:
    target[arm]=self.anchor;self.pause-=1
    if not self.pause:self.cooldown=40
  self.previous_height=float(current[2,3]);self.last_features={'visible':seen,'lag_rad':lag,'opposition_rad':opposition,'rise_m':float(rise),'holding':bool(self.pause)}
  return target
 def act(self,obs):
  raw=super().act(obs)[0]
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT reference')
  if self.t==1:return self.last_target[None,:].copy()
  target=raw.copy();bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Reference feasibility solve failed')
   target=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad],'max_correction_rad':float(np.max(np.abs(target-raw)))}),flush=True)
  target=self.govern(obs,target)
  return self.layout.pack(self.layout.unpack(target))[None,:]
