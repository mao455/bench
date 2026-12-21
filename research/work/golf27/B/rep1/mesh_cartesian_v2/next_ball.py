"""Release confirmation and observation of the next ball from current RGB."""
import cv2
import numpy as np
from vision import base, F
from stereo_pair_silhouette import triangulate, ROT, ORIGIN, effective_translation
from stereo_surface import F as SF


def cool_disks(rgb):
    r,g,b=[v.astype(float) for v in cv2.split(rgb)]
    mask=np.uint8((b>r-37)&(b>70))*255
    out=[]
    for c in cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv2.boundingRect(c)
        area=cv2.contourArea(c)
        if min(w,h)<6 or max(w,h)>29 or min(w,h)<.6*max(w,h) or area<.56*w*h:continue
        m=cv2.moments(c)
        out.append([m['m10']/area,m['m01']/area,np.sqrt(area/np.pi)])
    return out

def retained_golf(rgb,box,cal,confirmed_relative=None):
    """Use three views for delivery. During subsequent open approach only,
    allow current stereo with a previously confirmed box-relative identity.
    """
    if cal is None or box is None:return None
    left,right,top=[cool_disks(rgb['cam_'+v]) for v in ('stereo_left','stereo_right','overhead')]
    reg=cal['pooled']
    R=np.asarray(reg['rotation'])
    T=effective_translation(reg,ORIGIN)
    matches=[]
    for a in left:
        for b in right:
            fit=triangulate(a,b)
            if fit is None:continue
            v,r=fit
            W=R@(ROT@v+ORIGIN)+T
            C=base(W)
            delta=C-box
            if np.linalg.norm(delta[:2])>=.07 or not -.165<delta[2]<-.05:continue
            depth=1.8-W[2]
            uv=np.r_[320+F*W[0]/depth,240-F*W[1]/depth]
            overhead=any(np.linalg.norm(w[:2]-uv)*depth/F<.035 and abs(w[2]*depth/F-.021)<.006 for w in top)
            if not overhead:
                if confirmed_relative is None or abs(r-.021)>.005 or abs(a[2]-b[2])>1.8:continue
                if np.linalg.norm(delta-confirmed_relative)>.022:continue
            matches.append(C)
    return matches[0] if len(matches)==1 else None


class Retention:
    """Require a full open-hand observation window before withdrawal can finish."""
    def __init__(self):
        self.history=[]

    def update(self,tick,center,box,opened):
        if not opened or center is None or box is None:
            self.history=[]
            return False
        if self.history and self.history[-1][0]+1!=tick:
            self.history=[]
        self.history=(self.history+[(tick,center-box)])[-15:]
        tail=np.asarray([v for _,v in self.history[-6:]])
        return len(self.history)==15 and bool(np.max(np.linalg.norm(tail-np.median(tail,axis=0),axis=1))<.008)



def large_ball(image,top):
    gray=cv2.GaussianBlur(cv2.cvtColor(image,cv2.COLOR_RGB2GRAY),(5,5),1.)
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    rlo,rhi=(28,46) if top else (15,28)
    proposals=cv2.HoughCircles(gray,cv2.HOUGH_GRADIENT,1,20,param1=80,param2=22,minRadius=rlo,maxRadius=rhi)
    if proposals is None:return []
    out=[]
    for x,y,r in proposals[0]:
        u,v=round(x),round(y)
        if min(x,y,640-x,480-y)<r:continue
        d=int(np.ceil(r))
        roi=hsv[v-d:v+d+1,u-d:u+d+1]
        yy,xx=np.indices(roi.shape[:2])
        h,s,val=roi[(xx-d)**2+(yy-d)**2<(.91*r)**2].T
        purple=np.mean((h>120)&(h<165)&(s>35)&(val>60))
        if (top and purple<.012) or np.mean((s<55)&(val>110))<.4:continue
        out.append(np.array([x,y,r],float))
    return out


def soccer(rgb,cal):
    """Coarse supported position only. Check the two projected silhouettes."""
    if cal is None:return None
    top,left,right=[large_ball(rgb['cam_'+n],n=='overhead') for n in ('overhead','stereo_left','stereo_right')]
    reg=cal['pooled']
    R=np.asarray(reg['rotation'])
    T=effective_translation(reg,ORIGIN)
    out=[]
    for u,v,r in top:
        scale=(1.8-cal['plane_corrected'][2])/(F+r)
        radius=r*scale
        if not .059<radius<.087:continue
        point=np.array([(u-320)*scale,(240-v)*scale,1.8-scale*F])
        ray=ROT.T@(R.T@(point-T)-ORIGIN)
        if ray[2]<=0:continue
        k=SF/ray[2]
        uv=ray[:2]*k+[320,240]
        for a in left:
            if np.linalg.norm(a[:2]-uv)>7 or abs(a[2]-radius*k)>4:continue
            for b in right:
                if np.linalg.norm(b[:2]-uv+[.12*k,0])>7 or abs(b[2]-radius*k)>4:continue
                if abs(a[1]-b[1])>3 or abs(a[0]-b[0]-.12*k)>3:continue
                out.append(np.r_[base(point),radius])
    return out[0] if len(out)==1 else None
