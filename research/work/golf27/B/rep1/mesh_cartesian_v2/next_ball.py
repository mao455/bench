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

def upper_disks(rgb):
    """Recover a small upper arc over an orange occluder, never a lone colour patch."""
    r,g,b=[v.astype(float) for v in cv2.split(rgb)]
    mask=np.uint8((b>r-37)&(b>70))*255
    out=[]
    for c in cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv2.boundingRect(c)
        if not (8<=w<=15 and 6<=h<=15 and h>=.48*w and cv2.contourArea(c)>=.35*w*h):continue
        if min(x,y)<2 or x+w>=638 or y+h+6>=480:continue
        # Locate the upper edge by columns, including intermediate contour samples.
        region=mask[y:y+h,x:x+w]>0
        cols=np.flatnonzero(np.any(region,axis=0))
        if len(cols)<.85*w:continue
        top=np.argmax(region[:,cols],axis=0)
        radius=(w-1)/2
        predicted=radius-np.sqrt(np.maximum(0.,radius**2-(cols-radius)**2))
        if np.median(abs(top-predicted))>1.5 or np.quantile(abs(top-predicted),.8)>2.5:continue
        Y=slice(y+int(radius),y+h+6)
        X=slice(x,x+w)
        warm=(r[Y,X]>150)&(g[Y,X]>65)&(r[Y,X]>b[Y,X]+110)&(r[Y,X]>g[Y,X]+30)
        if warm.sum()<.15*w*w:continue
        out.append([x+radius,y+radius,radius])
    return out


def occluded_golf(rgb,box,cal,report=None):
    """Require three current views when a retained orange ball hides the lower edge."""
    left,right,top=rgb['cam_stereo_left'],rgb['cam_stereo_right'],rgb['cam_overhead']
    reg=cal['pooled']
    R=np.asarray(reg['rotation'])
    T=effective_translation(reg,ORIGIN)
    found=[]
    for a in upper_disks(left):
        for b in upper_disks(right):
            if abs(a[2]-b[2])>1.:continue
            fit=triangulate(a,b,epipolar_px=1.)
            if fit is None:continue
            v,radius=fit
            if abs(radius-.021)>.004:continue
            W=R@(ROT@v+ORIGIN)+T
            C=base(W)
            if np.linalg.norm(C[:2]-box[:2])>=.07 or not -.165<C[2]-box[2]<-.05:continue
            depth=1.8-W[2]
            uv=np.r_[320+F*W[0]/depth,240-F*W[1]/depth]
            for u,v,r in cool_disks(top):
                if abs(r*depth/F-.021)<.004 and np.linalg.norm(uv-[u,v])*depth/F<.025:
                    found.append(C)
    if len(found)>1 and report is not None:report['source']='ambiguous'
    return found[0] if len(found)==1 else None


def inside_rim(delta,shape):
    """Projected disk plus a 20 mm margin inside a measured rectangular footprint."""
    if shape is None:return False
    axes=np.asarray(shape['axes_xy'])
    half=np.asarray(shape['dimensions_m'])/2
    return bool(np.all(abs(axes.T@delta[:2])+.021+.020<half))


def retained_golf(rgb,box,cal,confirmed_relative=None,*,report=None,shape=None):
    """Use three views for delivery. During subsequent open approach only,
    allow current stereo with a previously confirmed box-relative identity.
    """
    if cal is None or box is None:return None
    left,right,top=[cool_disks(rgb['cam_'+v]) for v in ('stereo_left','stereo_right','overhead')]
    reg=cal['pooled']
    R=np.asarray(reg['rotation'])
    T=effective_translation(reg,ORIGIN)
    matches=[]
    peripheral=False
    for a in left:
        for b in right:
            fit=triangulate(a,b)
            if fit is None:continue
            v,r=fit
            W=R@(ROT@v+ORIGIN)+T
            C=base(W)
            delta=C-box
            if not -.165<delta[2]<-.05:continue
            off_center=np.linalg.norm(delta[:2])>=.07
            if off_center and not inside_rim(delta,shape):continue
            depth=1.8-W[2]
            uv=np.r_[320+F*W[0]/depth,240-F*W[1]/depth]
            overhead=any(np.linalg.norm(w[:2]-uv)*depth/F<.035 and abs(w[2]*depth/F-.021)<.006 for w in top)
            if off_center:
                if abs(r-.021)>.003 or abs(a[2]-b[2])>1. or abs(a[1]-b[1])>1.:continue
                disks=[w for w in top if np.linalg.norm(w[:2]-uv)*depth/F<.028
                       and abs(w[2]*depth/F-.021)<.003]
                if len(disks)!=1:continue
                u,y,_=disks[0]
                back=base([(u-320)*depth/F,(240-y)*depth/F,W[2]])
                if not inside_rim(back-box,shape):continue
                peripheral=True
            if not overhead:
                if confirmed_relative is None or abs(r-.021)>.005 or abs(a[2]-b[2])>1.8:continue
                if np.linalg.norm(delta-confirmed_relative)>.022:continue
            matches.append(C)
    if not matches:
        value=occluded_golf(rgb,box,cal,report)
        if report is not None:report.setdefault('source','missing')
        if value is not None and report is not None:report['source']='paired_upper_arc'
        return value
    if report is not None:report['source']=('rim_interior' if peripheral else 'disk') if len(matches)==1 else 'ambiguous'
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


def overhead_identity(image,center):
    """Only for an already confirmed stationary golf ball during open approach."""
    from vision import world
    W=world(center)
    scale=F/(1.8-W[2])
    xy=np.array([320+scale*W[0],240-scale*W[1]])
    near=[v for v in cool_disks(image)
          if abs(v[2]/scale-.021)<.004 and np.linalg.norm(v[:2]-xy)<.035*scale]
    return np.asarray(near[0]) if len(near)==1 else None


def still_visible(image,center,reference):
    if reference is None:return False
    disk=overhead_identity(image,center)
    return bool(disk is not None and np.linalg.norm(disk[:2]-reference[:2])<=2.
                and abs(disk[2]-reference[2])<=1.)
