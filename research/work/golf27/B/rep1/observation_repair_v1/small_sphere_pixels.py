"""Small gray-sphere proposals from local RGB contrast; no world position or labels."""
import cv2,numpy as np

def pixels(image):
 gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);smooth=cv2.GaussianBlur(gray,(3,3),.7)
 found=cv2.HoughCircles(smooth,cv2.HOUGH_GRADIENT,1.,8,param1=70,param2=9,minRadius=3,maxRadius=17);out=[]
 if found is None:return out
 for u,v,r in found[0]:
  x0=max(0,int(u-1.7*r-2));x1=min(image.shape[1],int(u+1.7*r+3));y0=max(0,int(v-1.7*r-2));y1=min(image.shape[0],int(v+1.7*r+3));yy,xx=np.ogrid[y0:y1,x0:x1];rho=np.hypot(xx-u,yy-v);inner=rho<.65*r;ring=(rho>1.2*r)&(rho<1.7*r);g=gray[y0:y1,x0:x1];h=hsv[y0:y1,x0:x1]
  if inner.sum()<6 or ring.sum()<10:continue
  contrast=float(np.median(g[ring])-np.median(g[inner]));sat=float(np.median(h[:,:,1][inner]));texture=float(np.std(g[inner]))
  if contrast<12 or sat>90 or texture>55:continue
  score=contrast/(10+texture)
  out.append(dict(pixel=[float(u),float(v),float(r)],score=score,contrast=contrast,saturation=sat,texture=texture))
 return sorted(out,key=lambda x:-x['score'])

def circles(image,K=None,dist=None):
 from vision import F
 out=[]
 for p in pixels(image):
  u,v,r=p['pixel']
  if K is None:ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);alpha=np.arctan(r/F)
  else:
   pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];ray=rays[0];alpha=np.median(np.arccos(np.clip(rays[1:]@ray,-1,1)))
  out.append((p['pixel'],ray,float(alpha),min(.95,.7+.03*p['score'])))
 return out
