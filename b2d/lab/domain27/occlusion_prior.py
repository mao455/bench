"""Legal observed relative motion before missing data; no outcome-based threshold."""
from b2d.lab.core import *
import numpy as np
SP=study_path('domain27')
def summarize():
 rows=[]
 for f in (SP/'history').glob('*/features.json'):
  d=read(f)['features'];seen=[];events=[]
  for r in d:
   if r['center'] is not None:seen.append(r)
   elif len(seen)>=2 and seen[-1]['tick']==r['tick']-1:
    now=seen[-1];prev=next((v for v in reversed(seen[:-1]) if 3<=now['tick']-v['tick']<=6),None)
    if prev is None:continue
    a=np.array(prev['center']);b=np.array(now['center']);P=np.array(prev['palm']);Q=np.array(now['palm']);dx=np.linalg.norm(b-a);rel=np.linalg.norm(Q[:3,:3].T@(b-Q[:3,3])-P[:3,:3].T@(a-P[:3,3]));x=float(dx-rel)
    events.append({'tick':r['tick'],'x_m':x,'world_motion_m':float(dx),'hand_relative_motion_m':float(rel),'error_band_m':.015,'prediction':'world_fixed' if x<-.015 else 'hand_fixed' if x>.015 else 'unknown','input_window':[prev['tick'],now['tick']]})
  rows.append({'layout_role':f.parent.name,'events':events})
 write(SP/'occlusion_prior.json',{'rows':rows,'rule':'signed world displacement minus palm-relative displacement over last3–6visible ticks before first missing tick','b':0,'delta_m':.015,'source':'legal historical q/RGB; truth and successes unused by feature rule','error_basis':'historical triangulation median5–8mm plus two endpoint errors and nominal camera uncertainty; wide15mm exploratory band','time':time.time()})
 return rows
if __name__=='__main__':print(json.dumps(summarize(),ensure_ascii=False))
