"""Offline evidence for the independent-arm calibration, without changing policy."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,extract,BR,BT
from .support_consensus import register_consensus

def main(mode='diagnostic'):
 sys.path.insert(0,str(PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r'));from stereo_surface import StereoSurface,ORIGIN
 if mode=='diagnostic':
  candidates=read(SP/'support_registration_independent_plan.json')['records']+read(SP/'support_registration_validation_plan.json')['records'];plan=dict(records=[r for r in candidates if r['layout'] in [1841,1867,1817,1827,1882,1832]],ticks=[400,600,800])
 else:
  planpath=SP/'support_consensus_validation_plan.json'
  if not planpath.exists():
   unique={}
   for r in read(SP/'all_scan_radii_corrected.json'):
    if r.get('study')=='reach27' and r.get('n',0)>800:unique.setdefault(r['layout'],r)
   keys=sorted(unique);records=[unique[keys[i]] for i in np.unique(np.linspace(0,len(keys)-1,20).astype(int))]
   write(planpath,dict(records=[dict(run=r['run'],layout=r['layout']) for r in records],ticks=[400,600,800],frozen_estimator_sha256=sha(PROJECT/'b2d/lab/attempt27/support_consensus.py'),criterion='no accepted support error over8mm and coverage at least80percent; stop if fails, no threshold inflation'))
  plan=read(planpath)
 G=Geometry();rows=[]
 for r in plan['records']:
  x,m=extract(LAB/'runs'/r['run'],r['layout'],G);s=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for t in plan['ticks']:
    im={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};s.detect(im['cam_stereo_left'],im['cam_stereo_right']);o=dict(available=False,reason='missing_surface') if s.last_surface is None else register_consensus(G,m['names'],x['q'][t],s.last_surface,BR,BT,ORIGIN);truth=.75+m['sample']['spatial']['table_height']['height_offset_m'];o.update(layout=r['layout'],tick=t,error_offline_mm=None if not o.get('plane_corrected') else 1000*(o['plane_corrected'][2]-truth));rows.append(o);print(r['layout'],t,o['available'],o.get('spread_m'),o['error_offline_mm'],flush=True)
  write(SP/f'support_consensus_{mode}_results.json',rows)
 accepted=[r for r in rows if r['available']];errors=np.array([r['error_offline_mm'] for r in accepted]);summary=dict(layouts=len(plan['records']),frames=len(rows),accepted=len(accepted),max_accepted_abs_error_mm=None if not len(errors) else float(abs(errors).max()),passed=bool(len(accepted)>=.8*len(rows) and len(errors) and np.all(abs(errors)<=8)))
 write(SP/f'support_consensus_{mode}_summary.json',summary);print(summary)
if __name__=='__main__':main(*sys.argv[1:])
