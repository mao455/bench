"""Legal RGB-only circle features; no selected policy or fitted threshold."""
import cv2
import numpy as np
import h5py
import io
import sys
from PIL import Image
from b2d.lab.core import LAB,read,write
from .state import SP


def inspect(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];out=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  for t in [2,123,298,min(871,len(f['robot/qpos'])-1)]:
   im=np.array(Image.open(io.BytesIO(np.array(f['cameras/cam_overhead/rgb'][t],np.uint8).tobytes())).convert('RGB'));gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV)
   gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1);grad=np.hypot(gx,gy)
   cs=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,20,param1=100,param2=18,minRadius=8,maxRadius=40);rows=[]
   if cs is None:continue
   for u,v,r in cs[0]:
    yy,xx=np.ogrid[:480,:640];dx=xx-u;dy=yy-v;rho=np.hypot(dx,dy);inner=rho<.65*r;bd=abs(rho-r)<2.5
    color=(hsv[:,:,0]>=4)&(hsv[:,:,0]<=35)&(hsv[:,:,1]>=120)&(hsv[:,:,2]>80);fraction=float(np.mean(color[inner]));ratio=float(np.mean(grad[bd])/(5+np.mean(grad[inner])))
    if fraction<.8:continue
    radial=abs((gx*dx+gy*dy)/np.maximum(1,rho));align=float(np.sum(radial[bd])/max(1,np.sum(grad[bd])))
    rows.append(dict(pixel=[float(u),float(v),float(r)],color=fraction,edge_ratio=ratio,radial_alignment=align,interior_grad=float(np.mean(grad[inner])),interior_saturation_std=float(np.std(hsv[:,:,1][inner]))))
   rows.sort(key=lambda r:r['radial_alignment'],reverse=True);out.append(dict(tick=t,candidates=rows));print(cid,t,rows[:8],flush=True)
 write(SP/f'{cid}_first_circle_diagnostic.json',dict(rows=out,scope='Legal RGB-only candidate statistics, no chosen controller or thresholds; no object truth or run identity used in feature computation.'))


if __name__=='__main__':inspect(sys.argv[1])
