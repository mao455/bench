"""Nominal overhead RGB geometry; no actual extrinsics or truth. SI throughout."""
import cv2,numpy as np
F=640*15./20.955
BASE_R=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
BASE_T=np.array([.5,-.43,.75])
def base(world):return BASE_R.T@(np.asarray(world)-BASE_T)
def world(p):return BASE_R@np.asarray(p)+BASE_T

def orange(image,previous=None,radius=None):
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    mask=cv2.inRange(hsv,np.array([4,190,90]),np.array([34,255,255]))
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    out=[]
    for c in contours:
        area=cv2.contourArea(c)
        if not 90<area<9500:continue
        (u,v),rp=cv2.minEnclosingCircle(c);fill=area/(np.pi*rp*rp)
        if not(5<rp<60 and fill>.65 and 20<u<620 and 15<v<465):continue
        r=rp*1.05/(F+rp) if radius is None else radius
        depth=1.05-r if radius is None else r*F/rp
        W=np.array([(u-320)*depth/F,-(v-240)*depth/F,1.8-depth]);C=base(W)
        if not .72<W[2]<1.5:continue
        distance=0. if previous is None else np.linalg.norm(C-previous)
        score=fill-.5*distance
        out.append((score,C,float(r),[u,v,rp],float(fill)))
    if not out:return None
    _,C,r,pix,fill=max(out,key=lambda z:z[0]);return dict(center=C,radius=r,pixel=pix,fill=fill,uncertainty=.012 if radius is None else .025)

def box(image,ball=None):
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);edges=cv2.Canny(gray,60,130)
    contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE);out=[]
    for c in contours:
        area=cv2.contourArea(c)
        if not 5000<area<60000:continue
        per=cv2.arcLength(c,True);p=cv2.approxPolyDP(c,.025*per,True)
        if len(p)!=4 or not cv2.isContourConvex(p):continue
        rect=cv2.minAreaRect(p);(u,v),(w,h),angle=rect
        ratio=max(w,h)/max(1,min(w,h));fill=area/max(1,w*h)
        if not(1.05<ratio<2.1 and fill>.88):continue
        if any((p[:,:,0]<10).ravel()) or any((p[:,:,0]>630).ravel()) or any((p[:,:,1]<10).ravel()) or any((p[:,:,1]>470).ravel()):continue
        # Plane height is a declared coarse container-rim prior; XY error propagated.
        depth=1.8-.90;C=base([(u-320)*depth/F,-(v-240)*depth/F,.90])
        near=0. if ball is None else np.linalg.norm(C[:2]-ball[:2])
        out.append((fill-.25*near,C,p[:,0,:].tolist(),area))
    if not out:return None
    _,C,p,a=max(out,key=lambda z:z[0]);return dict(center=C,corners=p,area=a,uncertainty=.035)
