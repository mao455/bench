"""Neutral sphere silhouettes on colored support, with luminance fallback."""
import cv2,numpy as np
from stereo_circle import circles as luminance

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
