"""Offline only, evaluate a legal stereo sphere hypothesis generator."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,write,read
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,card_source,extract,BR,BT
from .support_consensus import register_consensus
from .stereo_sphere_observer import hypotheses

def main():
 path=PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r';sys.path.insert(0,str(path));from stereo_surface import StereoSurface,ORIGIN
 from golf_vision import circles
 G=Geometry();surface=StereoSurface();specs=[('C035','choice27'),('C036','choice27'),('C006','choice27'),('C057','choice27'),('C061','choice27'),('C065','choice27'),('A018','attempt27'),('A019','attempt27')];plan=SP/'stereo_sphere_probe_plan.json'
 if not plan.exists():write(plan,dict(specs=specs,ticks=list(range(350,501,10)),positive='a supported sphere-like cluster within15mm of offline labeled golf',negative='no confidently selected sphere if candidates are ambiguous or unfit',false_detection_mm=50,truth_use='only after estimates, never input',promotion='no promotion from these inspected design cases; require independent layouts and same-input actual command fork'))
 out=[]
 for cid,study in specs:
  c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);rows=[]
  with h5py.File(PROJECT/m['source']) as f:
   for t in range(350,min(501,m['n']),10):
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);reg=dict(available=False) if surface.last_surface is None else register_consensus(G,m['names'],x['q'][t],surface.last_surface,BR,BT,ORIGIN);cands,report=hypotheses(surface.last_surface,reg,circles(rgb['cam_stereo_left']),BR,BT,ORIGIN)
    errors=[float(np.linalg.norm(np.asarray(d['center'])-x['C'][t,1])*1000) for d in cands];rows.append(dict(tick=t,candidates=cands,errors_offline_mm=errors,report=report,calibration_available=reg.get('available',False)))
  summary=dict(card=cid,frames=len(rows),calibration_available=sum(v['calibration_available'] for v in rows),any_candidate=sum(bool(v['candidates']) for v in rows),unique_candidate=sum(len(v['candidates'])==1 for v in rows),unique_good15=sum(len(v['candidates'])==1 and v['errors_offline_mm'][0]<=15 for v in rows),unique_bad50=sum(len(v['candidates'])==1 and v['errors_offline_mm'][0]>50 for v in rows),contains_good15=sum(any(e<=15 for e in v['errors_offline_mm']) for v in rows));out.append(dict(summary=summary,rows=rows));write(SP/'stereo_sphere_probe_results.json',dict(cases=out,scope='offline observation probe; no simulation/ACT query/no controller change'));print(summary,flush=True)
if __name__=='__main__':main()
