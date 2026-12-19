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
