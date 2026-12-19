"""Neutral sphere silhouettes on colored support, with luminance fallback."""
import cv2,numpy as np
from stereo_circle import circles as luminance


def texture_circles(image,with_boundary=False):
 """Neutral islands with measured radial edges; geometry gates remain downstream."""
 gray=cv2.GaussianBlur(cv2.cvtColor(image,cv2.COLOR_RGB2GRAY),(3,3),.5)
 hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
 proposals=cv2.HoughCircles(gray,cv2.HOUGH_GRADIENT,1,10,param1=100,param2=18,minRadius=4,maxRadius=18)
 if proposals is None:return []
 yy,xx=np.ogrid[:image.shape[0],:image.shape[1]];out=[]
 gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1);magnitude=np.hypot(gx,gy)
 angles=np.linspace(0,2*np.pi,64,endpoint=False);cx=np.cos(angles);cy=np.sin(angles)
 for u,v,r in proposals[0]:
  if min(u,v)<1.8*r or u+1.8*r>=image.shape[1] or v+1.8*r>=image.shape[0]:continue
  distance=np.hypot(xx-u,yy-v);inside=distance<.7*r;annulus=(distance>1.2*r)&(distance<1.8*r)
  saturation,value=np.median(hsv[inside],axis=0)[1:];inner=float(gray[inside].std());outer=float(gray[annulus].std())
  if saturation>80 or value<100 or outer<20 or inner>=.5*outer:continue
  radial=[];strength=[];pixels=[]
  for scale in (.9,1.,1.1):
   x=np.rint(u+r*scale*cx).astype(int);y=np.rint(v+r*scale*cy).astype(int)
   dot=abs(gx[y,x]*cx+gy[y,x]*cy);valid=(dot>25)&(dot>.8*magnitude[y,x]);radial.append(valid);strength.append(np.where(valid,dot,0));pixels.append(np.stack([x,y],axis=1))
  coverage=float(np.mean(np.any(radial,axis=0)))
  if coverage<.85:continue
  proposal=dict(pixel=[float(u),float(v),float(r)],source='neutral_circle_on_textured_support',interior_std=inner,surrounding_std=outer,radial_coverage=coverage)
  if with_boundary:
   best=np.argmax(strength,axis=0);valid=np.any(radial,axis=0)
   proposal['boundary_pixels']=np.asarray(pixels)[best,np.arange(len(angles))][valid].tolist()
  out.append(proposal)
 return out

def circles(image):
 hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);out=luminance(image)
 for saturation in (12,30,60,100):
  mask=np.uint8((hsv[:,:,1]<saturation)&(hsv[:,:,2]>45))*255;contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for contour in contours:
   area=cv2.contourArea(contour)
   if not 6<area<1500:continue
   (u,v),r=cv2.minEnclosingCircle(contour);fill=area/(np.pi*r*r);perimeter=cv2.arcLength(contour,True);roundness=4*np.pi*area/max(perimeter*perimeter,1.)
   if not 1.5<r<20 or fill<.62 or roundness<.55 or u-r<1 or v-r<1 or u+r>=639 or v+r>=479:continue
   if any(np.linalg.norm(np.array([u,v])-np.array(x['pixel'][:2]))<1.5 and .8<r/x['pixel'][2]<1.25 for x in out):continue
   out.append(dict(pixel=[float(u),float(v),float(r)],source='neutral_chromatic_component',saturation_threshold=saturation,fill=float(fill),roundness=float(roundness)))
 return out


def edge_circles(image):
 """Closed neutral silhouettes; median interior contrast alone can miss a sphere."""
 gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
 contours,_=cv2.findContours(cv2.Canny(gray,25,65),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);contours=list(contours)+neutral_contours(image);out=[]
 for contour in contours:
  if len(contour)<15:continue
  (u,v),(a,b),angle=cv2.fitEllipse(contour);r=min(a,b)/2
  if not 2.5<r<18 or min(a,b)/max(a,b)<.72 or not .7<cv2.contourArea(contour)/(np.pi*a*b/4)<1.2:continue
  if u-r<2 or v-r<2 or u+r>637 or v+r>477:continue
  mask=np.zeros(image.shape[:2],np.uint8);cv2.ellipse(mask,((u,v),(a*.65,b*.65),angle),255,-1);colors=hsv[mask>0]
  if len(colors)<6 or np.median(colors[:,1])>100 or np.median(colors[:,2])<60:continue
  if any(np.linalg.norm(np.array([u,v])-x['pixel'][:2])<2 for x in out):continue
  out.append(dict(pixel=[u,v,r],source='closed_edge_ellipse'))
 return out


def neutral_contours(image):
 """Stable gray regions recover closed silhouettes when Canny fragments a rim."""
 gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mser=cv2.MSER_create(4,12,1800);regions,_=mser.detectRegions(gray);out=[];centers=[]
 for points in regions:
  hull=cv2.convexHull(points.reshape(-1,1,2));x,y,w,h=cv2.boundingRect(hull);area=cv2.contourArea(hull)
  if min(w,h)<5 or max(w,h)>65 or min(w,h)/max(w,h)<.6 or area/(w*h)<.55:continue
  (u,v),r=cv2.minEnclosingCircle(hull)
  if not 2.5<r<35 or any(np.linalg.norm(np.array([u,v])-c[:2])<1 and abs(r-c[2])<1 for c in centers):continue
  pixels=hsv[points[:,1],points[:,0]]
  if np.median(pixels[:,1])>100 or np.median(pixels[:,2])<60:continue
  mask=np.zeros((h+2,w+2),np.uint8);cv2.drawContours(mask,[hull-np.array([[[x-1,y-1]]])],-1,255,-1);contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
  if not contours:continue
  out.append(contours[0]+np.array([[[x-1,y-1]]]));centers.append(np.array([u,v,r]))
 return out
