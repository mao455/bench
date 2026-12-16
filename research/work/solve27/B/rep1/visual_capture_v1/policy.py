"""ACT plus online image-Jacobian servo for a nearby small pale round target.
The Jacobian is identified from this episode's measured arm motion and RGB.
No world coordinates, object dimensions, depth, episode ID, or audit input.
"""
import json,cv2,numpy as np
from scipy.optimize import lsq_linear
from b2d.lab.act_adapter import OfficialACT
class Policy(OfficialACT):
 def reset(self):
  super().reset();self.center=None;self.arm_q=None;self.J=np.zeros((2,6));self.P=np.eye(6)*1e4;self.samples=0;self.missing=0;self.capture=0;self.capture_start=None;self.hand_hold=None;self.cooldown=0
 def detect(self,image):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
  # Orange target near the grasp region vetoes this pale-target correction.
  orange=cv2.inRange(hsv,np.array([8,125,90]),np.array([38,255,255]))
  if np.count_nonzero(orange[160:420,180:430])>1300:return None
  gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);circles=cv2.HoughCircles(cv2.GaussianBlur(gray,(7,7),1.2),cv2.HOUGH_GRADIENT,1.2,45,param1=90,param2=24,minRadius=12,maxRadius=60)
  candidates=[]
  if circles is not None:
   for x,y,r in circles[0]:
    if not(160<x<460 and 200<y<430):continue
    crop=hsv[int(y-r*.4):int(y+r*.4),int(x-r*.4):int(x+r*.4)]
    if not crop.size or np.median(crop[:,:,1])>=90 or np.median(crop[:,:,2])<=60:continue
    c=np.array([x,y],float);score=y if self.center is None else -np.linalg.norm(c-self.center)
    if self.center is None or np.linalg.norm(c-self.center)<70:candidates.append((score,c,float(r)))
  return max(candidates,key=lambda x:x[0])[1:] if candidates else None
 def act(self,obs):
  raw=super().act(obs)[0]
  if not np.isfinite(raw).all():raise ValueError('Nonfinite native reference')
  if self.t==1:return self.last_target[None,:].copy()
  proposal=raw.copy();bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Reference feasibility solve failed')
   proposal=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad],'correction_rad':float(np.max(np.abs(proposal-raw)))}),flush=True)
  ids=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];q=obs.q[ids].astype(float);detection=self.detect(obs.rgb['cam_wrist_right']);target=proposal.copy()
  if detection is not None:
   center,radius=detection
   if self.center is not None and self.arm_q is not None:
    dq=q-self.arm_q;dy=center-self.center
    if 1e-5<float(dq@dq)<.03 and np.linalg.norm(dy)<35:
     gain=self.P@dq/(.995+dq@self.P@dq);self.J+=np.outer(dy-self.J@dq,gain);self.P=(self.P-np.outer(gain,dq)@self.P)/.995;self.samples+=1
   # Nominal wrist-image grasp center: calibration in image pixels, not a scene location.
   error=np.array([320.,255.])-center;svals=np.linalg.svd(self.J,compute_uv=False)
   if self.cooldown:self.cooldown-=1
   hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand']]
   reliable=self.samples>=8 and svals[-1]>12 and radius<55
   if reliable and np.linalg.norm(error)>25 and radius>16 and not self.capture and not self.cooldown:
    self.capture=60;self.capture_start=float(np.linalg.norm(error));self.hand_hold=self.last_target[hand].copy()
    print(json.dumps({'capture_start':self.t,'target_pixel':center.tolist(),'initial_error_px':self.capture_start,'prediction':'reduce image error30percent within60decisions then resume closure','before_action':True}),flush=True)
   if self.capture:
    if np.linalg.norm(error)<20:
     print(json.dumps({'capture_release':self.t,'reason':'aligned','error_px':float(np.linalg.norm(error))}),flush=True);self.capture=0;self.cooldown=60
    elif reliable:
     # Closed-loop integration around our own command replaces a transient bias
     # added to ACT. Hold the present hand aperture until image alignment.
     dq=self.J.T@np.linalg.solve(self.J@self.J.T+np.eye(2)*900,error*.18)
     dq*=min(1.,.015/(np.max(np.abs(dq))+1e-12));proposed=self.last_target[ids].astype(float)+dq
     fit=lsq_linear(np.eye(6),proposed,bounds=(self.layout.lower[ids].astype(float)+1e-5,self.layout.upper[ids].astype(float)-1e-5),method='bvls')
     if not fit.success:raise ValueError('Capture feasible target solve failed')
     target[ids]=fit.x;target[hand]=self.hand_hold;self.capture-=1
     if self.t%5==0:print(json.dumps({'capture_servo':self.t,'target_pixel':center.tolist(),'error_px':float(np.linalg.norm(error)),'initial_error_px':self.capture_start,'remaining':self.capture,'uncertainty_px':6,'dq':dq.tolist()}),flush=True)
     if not self.capture:self.cooldown=60;print(json.dumps({'capture_release':self.t,'reason':'timeout','error_px':float(np.linalg.norm(error))}),flush=True)
    else:self.capture=0;self.cooldown=30
   self.center=center;self.arm_q=q;self.missing=0
  else:
   self.missing+=1
   if self.missing>=5:self.center=None;self.arm_q=None;self.J[:]=0;self.P=np.eye(6)*1e4;self.samples=0;self.capture=0;self.cooldown=30
  # Declared velocity-aware interpolation, retaining the final named-joint rejector.
  for group,names in self.layout.groups.items():
   gi=[self.layout.names.index(n) for n in names];delta=target[gi]-self.last_target[gi];limit=.045 if 'arm' in group else .10;alpha=min(1.,limit/(np.max(np.abs(delta))+1e-12));target[gi]=self.last_target[gi]+alpha*delta
  return self.layout.pack(self.layout.unpack(target))[None,:]
