"""Independent source admission extension; original lower-support gate remains."""
import numpy as np
from source_parent import SupportSource as Parent
from source_domain import choose,hand_gap
from vision import BASE_R,BASE_T
class SupportSource(Parent):
 def choose(self,p,obs,primary,alternatives):
  result,report=super().choose(p,obs,primary,alternatives);gap=hand_gap(p.routes.geometry,p.layout.names,obs.q,p.C,p.radius)
  selected,new=choose(result,alternatives,self.plane,None if self.observed is None else p.t-1-self.observed,p.C,p.radius,gap,BASE_R,BASE_T)
  p.event('golf27_source_gate',**new,parent_source=None if result is None else result.get('source','overhead_nominal'),parent_center_m=None if result is None else np.asarray(result['center']).tolist(),final_center_m=None if selected is None else np.asarray(selected['center']).tolist(),extra_ACT_calls=0,source_version='precontact_source_v1')
  report['precontact_upper_bound']=new
  return selected,report
