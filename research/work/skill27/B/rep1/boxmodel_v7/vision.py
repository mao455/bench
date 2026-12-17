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
    # Open-box appearance/size prior from historical RGB, not an episode lookup.
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    masks=[cv2.Canny(gray,60,130),cv2.inRange(hsv,np.array([0,0,105]),np.array([42,150,255]))]
    out=[]
    for kind,mask in enumerate(masks):
        contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            area=cv2.contourArea(c)
            if not 5500<area<48000:continue
            rect=cv2.minAreaRect(c);(u,v),(w,h),angle=rect
            long,short=max(w,h),min(w,h);fill=area/max(1,w*h)
            if not(135<long<245 and 85<short<180 and 1.1<long/short<1.95 and fill>.66):continue
            xm,ym=int(u),int(v)
            patch=hsv[max(0,ym-20):min(480,ym+20),max(0,xm-25):min(640,xm+25)]
            if patch.size<60:continue
            hue,sat,value=np.median(patch.reshape(-1,3),axis=0)
            if not(hue<43 and sat>22 and value>90):continue
            size_error=abs(np.log(long/196.))+abs(np.log(short/136.))
            depth=.90;C=base([(u-320)*depth/F,-(v-240)*depth/F,.90])
            near=0. if ball is None else np.linalg.norm(C[:2]-ball[:2])
            score=fill-.4*size_error-.15*near
            out.append((score,C,cv2.boxPoints(rect).tolist(),area,fill,kind))
    if not out:return None
    score,C,corners,area,fill,kind=max(out,key=lambda x:x[0])
    if score<.35:return None
    return dict(center=C,corners=corners,area=area,uncertainty=.040,fill=fill,source='partial_oriented_box_appearance_prior')

def wrist_ball(image,T,K,dist,radius,previous):
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([4,170,85]),np.array([34,255,255]));cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);out=[]
    for c in cs:
        area=cv2.contourArea(c)
        if not 80<area<110000:continue
        (u,v),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
        if not 6<r<180 or fill<.66:continue
        pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float)
        rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None]
        alpha=np.median(np.arccos(np.clip(rays[1:]@rays[0],-1,1)))
        if not .02<alpha<1.1:continue
        pc=rays[0]*radius/np.sin(alpha);C=T[:3,3]+T[:3,:3]@pc
        if not -.015<C[2]<.7:continue
        delta=0 if previous is None else np.linalg.norm(C-previous)
        if delta>.16:continue
        out.append((fill-2*delta,C,[u,v,r]))
    if not out:return None
    fill,C,pix=max(out,key=lambda x:x[0]);return dict(center=C,radius=radius,pixel=pix,uncertainty=.025,fill=fill,source='fresh_wrist_silhouette_and_initial_visual_scale')
