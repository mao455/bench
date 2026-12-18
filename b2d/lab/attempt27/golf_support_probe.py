"""Compare original versus registered support in the same legal golf observer."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,read,write
from b2d.lab.reach27.geometry import Geometry,URDF
from .signals import SP,card_source,extract,BR,BT
from .support_consensus import register_consensus

def main():
 path=PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r';sys.path.insert(0,str(path));from golf_plane import PlaneGolf
 from stereo_surface import ORIGIN
 from robot import Robot
 robot=Robot(URDF);G=Geometry();local=np.array(read(path/'capture_prior.json')['held_center_local_m']);out=[]
 class Calibrated(PlaneGolf):
  def __init__(self):
   super().__init__();self.current_q=None;self.names=None;self.registration=None;original=self.surface.detect
   def detect(*args,**kwargs):
    result=original(*args,**kwargs)
    if self.surface.last_surface is not None:
     self.registration=register_consensus(G,self.names,self.current_q,self.surface.last_surface,BR,BT,ORIGIN)
     if self.registration['available']:
      world,valid,height,hsv,plane=self.surface.last_surface;plane=np.asarray(self.registration['plane_corrected']);height=world[:,:,2]-world[:,:,:2]@plane[:2]-plane[2];self.surface.last_surface=(world,valid,height,hsv,plane)
    return result
   self.surface.detect=detect
 specs=[('C035','choice27'),('C036','choice27'),('C006','choice27'),('C057','choice27'),('C061','choice27'),('C065','choice27'),('A018','attempt27'),('A019','attempt27')]
 for cid,study in specs:
  c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);old=PlaneGolf();new=Calibrated();new.names=m['names'];rows=[]
  with h5py.File(PROJECT/m['source']) as f:
   for t in range(350,min(551,m['n']),5):
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_overhead','cam_stereo_left','cam_stereo_right']};P=robot.pose(dict(zip(m['names'],map(float,x['q'][t]))));anchor=P[:3,:3]@local+P[:3,3];new.current_q=x['q'][t];a=old.update(t,rgb,anchor);b=new.update(t,rgb,anchor)
    row=dict(tick=t,calibration_available=bool(new.registration and new.registration['available']),old_center=None if a is None else np.asarray(a['center']).tolist(),new_center=None if b is None else np.asarray(b['center']).tolist(),old_error_offline_mm=None if a is None else float(np.linalg.norm(a['center']-x['C'][t,1])*1000),new_error_offline_mm=None if b is None else float(np.linalg.norm(b['center']-x['C'][t,1])*1000));rows.append(row)
  summary=dict(card=cid,layout=c['episodes'][0],frames=len(rows),calibration_available=sum(r['calibration_available'] for r in rows))
  for method in ['old','new']:
   errors=[r[f'{method}_error_offline_mm'] for r in rows if r[f'{method}_error_offline_mm'] is not None];summary[method]=dict(selected=len(errors),within15mm=sum(e<=15 for e in errors),over50mm=sum(e>50 for e in errors),median_error_mm=None if not errors else float(np.median(errors)))
  out.append(dict(summary=summary,rows=rows));write(SP/'golf_support_source_probe.json',dict(cases=out,scope='same recorded legal RGB/q history350..550; only observer support plane changes. Object truth labels error offline after estimates. No controller or physical improvement implied.'));print(summary,flush=True)
if __name__=='__main__':main()
