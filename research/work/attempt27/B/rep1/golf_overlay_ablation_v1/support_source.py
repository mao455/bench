"""Current RGB/encoder support model for pre-capture source acceptance."""
import numpy as np
from stereo_surface import StereoSurface,ORIGIN
from vision import BASE_R,BASE_T
from b2d.lab.attempt27.support_consensus import register_consensus
from b2d.lab.attempt27.support_observation import choose_supported
class SupportSource:
 def __init__(self):self.surface=StereoSurface();self.attempted=None;self.observed=None;self.plane=None;self.calibration=None
 def choose(self,p,obs,primary,alternatives):
  tick=p.t-1
  if self.attempted is None or tick-self.attempted>=5:
   self.attempted=tick;self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
   self.calibration=dict(available=False,reason='stereo_support_unavailable') if self.surface.last_surface is None else register_consensus(p.routes.geometry,p.layout.names,obs.q,self.surface.last_surface,BASE_R,BASE_T,ORIGIN)
   if self.calibration.get('available'):self.plane=np.asarray(self.calibration['plane_corrected']);self.observed=tick
  result,report=choose_supported(primary,alternatives,self.plane,None if self.observed is None else tick-self.observed,p.radius,BASE_R,BASE_T)
  report['calibration']=self.calibration;report['goal_source_before']=None if primary is None else primary.get('source','overhead');report['extra_ACT_calls']=0
  return result,report
