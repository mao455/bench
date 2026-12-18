"""Legal stereo support plane and a final-command geometric surface contract."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from stereo_surface import StereoSurface
from tracking_guard import checked
from vision import BASE_R,BASE_T,world
from stereo_surface import ORIGIN
from b2d.lab.attempt27.support_consensus import register_consensus
from b2d.lab.attempt27.static_support import support_domain

class SurfaceGuard:
 def __init__(self):
  self.surface=StereoSurface();self.history=[];self.observed_tick=None;self.last_prediction=None;self.corners={};self.consecutive=0;self.margin=.010;self.registration=None
 def update(self,p,obs,tick):
  if tick%5:return
  self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
  if self.surface.last_surface is None:
   self.registration=dict(available=False,reason='current_stereo_surface_unavailable');return
  self.registration=register_consensus(p.routes.geometry,p.layout.names,obs.q,self.surface.last_surface,BASE_R,BASE_T,ORIGIN)
  if not self.registration['available']:return
  plane=np.asarray(self.registration['plane_corrected'])
  self.history.append((tick,plane));self.history=self.history[-3:];self.observed_tick=tick
 def clearance(self,p,vector,plane):
  g=p.routes.geometry;poses=g.poses(dict(zip(p.layout.names,map(float,vector))));out=[]
  if not self.corners:
   bits=np.array([[x,y,z] for x in [0,1] for y in [0,1] for z in [0,1]])
   for i,name in enumerate(g.names):
    if name.startswith(('right_finger','left_finger')):self.corners[name]=g.bounds[i,0]+bits*(g.bounds[i,1]-g.bounds[i,0])
  for side in ['right','left']:
   points=np.concatenate([v@poses[name][:3,:3].T+poses[name][:3,3] for name,v in self.corners.items() if name.startswith(side+'_')]);w=np.array([world(v) for v in points]);out.append(float(np.min(w[:,2]-w[:,:2]@plane[:2]-plane[2])))
  return out
 def apply(self,p,obs,nominal,tick):
  self.update(p,obs,tick)
  if len(self.history)<3:return nominal,dict(decision='retain_checked_parent',reason='plane_history_unknown',changed=False,calibration=self.registration)
  age=tick-self.observed_tick;plane=np.median([v for _,v in self.history],axis=0)
  xyz=np.array([[0.,0.],[.6,.5],[-.6,.5]])
  heights=np.array([xyz@v[:2]+v[2] for _,v in self.history]);spread=float(np.max(np.ptp(heights,axis=0)))
  measured=self.clearance(p,obs.q,plane);issued=self.clearance(p,nominal,plane)
  pred=support_domain(measured,issued,age,spread,1190-tick,margin=self.margin);self.last_prediction=pred
  if pred['decision']!='raise_reference':return nominal,dict(**pred,changed=False,plane=plane.tolist(),calibration=self.registration)
  target=nominal.copy();names=p.layout.names;last=p.last_target;solves=[]
  for side,i in [('right',0),('left',1)]:
   if issued[i]>=self.margin:continue
   arm=p.layout.groups[side+'_arm'];ai=[names.index(n) for n in arm];link=side+'_palm_link';q=dict(zip(names,map(float,target)));T=p.robot.pose(q,link);goal=T[:3,3]+np.array([0.,0.,min(.08,self.margin-issued[i])]);R=T[:3,:3];seed=target[ai]
   lo=np.maximum(p.layout.lower[ai]+1e-5,last[ai]-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,last[ai]+.04)
   # Keep the inherited 0.08 measured tracking bound as well as command slew.
   lo=np.maximum(lo,obs.q[ai]-.08);hi=np.minimum(hi,obs.q[ai]+.08)
   if np.any(hi-lo<2e-6):solves.append(dict(side=side,status='tracking_interval_empty'));continue
   def residual(v):
    d=q.copy();d.update(zip(arm,v));P=p.robot.pose(d,link)
    return np.r_[P[:3,3]-goal,.15*Rotation.from_matrix(R.T@P[:3,:3]).as_rotvec(),.001*(v-seed)]
   fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=20);trial=target.copy();trial[ai]=fit.x
   before=self.clearance(p,target,plane)[i];after=self.clearance(p,trial,plane)[i]
   if after>before+.0001:target=trial;solves.append(dict(side=side,status='raised_reference',clearance_gain_m=after-before))
   else:solves.append(dict(side=side,status='finite_solver_no_progress'))
  valid,bad,samples=checked(p.routes.geometry,names,obs.q,target)
  if not valid:target=nominal.copy()
  final=self.clearance(p,target,plane);changed=bool(np.max(np.abs(target-nominal))>1e-7)
  self.consecutive=self.consecutive+1 if changed else 0
  # This contract can reject its own protected proposal; a partial correction
  # is labelled partial, never silently reported as a certified safe command.
  post=support_domain(measured,final,age,spread,1190-tick,margin=self.margin)
  return target,dict(**pred,changed=changed,plane=plane.tolist(),calibration=self.registration,nominal_clearance_m=issued,final_clearance_m=final,post_protection_allow=post['allow'],solves=solves,path_valid=valid,blocking_pairs=bad,path_samples=samples,consecutive_corrections=self.consecutive,decision_after_protection='admitted' if post['allow'] else 'partial_margin_recovery' if changed else 'parent_protection_retained',intent='increase lowest nominal finger surface above current RGB support plane, preserve hand proposal',allowed_side_effects='bounded vertical arm correction <=80mm per solve, inherited slew and tracking limits',estimated_ticks=10)
