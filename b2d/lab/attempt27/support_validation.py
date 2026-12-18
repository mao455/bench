"""Frozen independent-layout screen of robot/stereo support registration.
Object poses and audit truth are loaded only outside the estimator for labels.
"""
import sys,time
import cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,extract,BR,BT
from .support_registration_probe import register_surface

def main():
 dest=SP/'support_registration_independent_plan.json'
 if not dest.exists():
  rows=read(SP/'all_scan_radii_corrected.json');available={}
  for r in rows:
   if r.get('study')=='choice27' and r.get('n',0)>800 and r['layout'] not in [1830,1884]:available.setdefault(r['layout'],r)
  keys=sorted(available);chosen=[available[keys[i]] for i in np.unique(np.linspace(0,len(keys)-1,20).astype(int))]
  write(dest,dict(created=time.time(),selection='20 evenly spaced independent historical layout IDs, first available record per layout; no outcome filtering',ticks=[400,600,800],excluded_design_layouts=[1830,1884],records=[dict(run=r['run'],layout=r['layout']) for r in chosen],estimator_sha256=sha(PROJECT/'b2d/lab/attempt27/support_registration_probe.py'),criterion='no claim of worst-case bound; report unavailable and all errors, stratify fit residual and evaluate whether fit screens calibration failure'))
 plan=read(dest);sys.path.insert(0,str(PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r'));from stereo_surface import StereoSurface
 G=Geometry();out=[]
 for r in plan['records']:
  run=LAB/'runs'/r['run'];x,m=extract(run,r['layout'],G);s=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for tick in plan['ticks']:
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']}
    s.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right'])
    o=dict(available=False,reason='stereo_surface_unavailable') if s.last_surface is None else register_surface(G,m['names'],x['q'][tick],s.last_surface)
    true=.75+m['sample']['spatial']['table_height']['height_offset_m'];palm=x['palm'][tick,:,:3,3]@BR.T+BT
    o.update(run=run.name,layout=r['layout'],tick=tick,truth_height_offline=true,error_after_mm=None if not o.get('available') else 1000*(o['plane_corrected'][2]-true),error_before_at_palms_mm=None if s.last_surface is None else ((palm[:,:2]@s.last_surface[-1][:2]+s.last_surface[-1][2]-true)*1000).tolist())
    out.append(o);write(SP/'support_registration_independent_results.json',dict(plan_sha256=sha(dest),rows=out));print(r['layout'],tick,o.get('error_after_mm'),o.get('median_robot_fit_mm'),flush=True)
 if out:
  values=np.array([o['error_after_mm'] for o in out if o.get('available')]);summary=dict(layouts=len(plan['records']),frames=len(out),available=len(values),median_error_mm=float(np.median(values)),abs_error_quantiles_mm=np.quantile(abs(values),[.5,.9,.95,1]).tolist(),scope='historical independent-layout calibration error; no dynamic or compliance certification')
  write(SP/'support_registration_independent_summary.json',summary);print(summary)
if __name__=='__main__':main()
