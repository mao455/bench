"""Offline eligibility check for RGB stereo golf observations; labels joined afterward."""
import sys,io,time
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import *
from .state import SP

def candidates(surface,left):
 import cv2
 from golf_vision import circles
 from stereo_surface import ORIGIN,ROT,F
 from vision import base
 if surface.last_surface is None:return []
 world,valid,height,hsv,plane=surface.last_surface;out=[]
 for pix,_,alpha,fill in circles(left):
  u,v,r=pix;yy,xx=np.ogrid[:480,:640];mask=(xx-u)**2+(yy-v)**2<(.65*r)**2;mask&=valid
  h=height[mask];pts=world[mask]
  if len(h)<6:continue
  med=float(np.median(h));spread=float(np.quantile(h,.9)-np.quantile(h,.1));ray=ROT@np.array([(u-320)/F,(v-240)/F,1.]);den=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
  if abs(den)<.1:continue
  z=(plane[2]+.021-ORIGIN[2]+plane[0]*ORIGIN[0]+plane[1]*ORIGIN[1])/den;W=ORIGIN+z*ray;size=r*z/F
  if not (.014<size<.03 and .008<med<.065 and spread<.045 and np.linalg.norm(base(W))<1.1):continue
  score=abs(size-.021)+.3*abs(med-.034)+.1*spread-.003*fill
  out.append(dict(center_m=base(W).tolist(),pixel=pix,height_m=med,spread_m=spread,radius_m=size,score=score))
 return sorted(out,key=lambda x:x['score'])

def main():
 path=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(path));from stereo_surface import StereoSurface
 rows=[]
 for cid in ['G001','G003','G005','G007','G009','G010','G011','G013']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];truth=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz');surface=StereoSurface()
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
   for tick in [340,370,390,410,430,450]:
    rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']};start=time.monotonic();surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);out=candidates(surface,rgb['cam_stereo_left']);elapsed=time.monotonic()-start
    # Independent labels never enter the candidate generator or its ranking.
    errors=[float(np.linalg.norm(np.array(o['center_m'])-truth['C'][tick,1])) for o in out];rows.append(dict(card=cid,tick=tick,elapsed_s=elapsed,candidates=out,offline_errors_m=errors));print(cid,tick,len(out),[round(v*1000,1) for v in errors[:4]],flush=True)
 write(SP/'stereo_golf_probe.json',dict(rows=rows,simulation_calls=0,decision='Not admitted until coverage and false identity are reviewed',input_scope='two legal RGB views and nominal camera/size priors'))
if __name__=='__main__':main()
