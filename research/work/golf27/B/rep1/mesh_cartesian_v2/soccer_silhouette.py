"""Fit a soccer silhouette in each current image, independently of hand height."""
from itertools import combinations

import cv2
import numpy as np

from registration_transform import effective_translation
from stereo_surface import ORIGIN, ROT, F as SF
from vision import F, base, world


_CAMERAS=('cam_overhead','cam_stereo_left','cam_stereo_right')
_TRIPLES=np.array(list(combinations(range(24),3))).T


def _cone(image,top,guess,radius):
    """Unit rays tangent to one sphere lie on a plane normal to its bearing."""
    f=F if top else SF
    if not np.isfinite(guess).all() or guess[2]<.15:return None
    uv=f*guess[:2]/guess[2]+[320,240]
    size=radius*f/guess[2]
    if not 10<size<80 or np.any(uv<size+2) or np.any(uv>[638-size,478-size]):return None
    margin=int(np.ceil(size*1.9+3))
    x,y=np.rint(uv).astype(int)
    offset=np.maximum([x-margin,y-margin],0)
    patch=image[offset[1]:y+margin,offset[0]:x+margin]
    gray=cv2.GaussianBlur(cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY),(3,3),.85)
    row,col=np.nonzero(cv2.Canny(gray,32,72))
    px=col+offset[0]-uv[0]
    py=row+offset[1]-uv[1]
    dist=np.hypot(px,py)
    gx,gy=[cv2.Sobel(gray,cv2.CV_32F,u,1-u)[row,col] for u in (1,0)]
    align=abs(px*gx+py*gy)/np.maximum(1.,dist*np.hypot(gx,gy))
    use=(dist>.43*size)&(dist<1.72*size)&(align>.70)
    if not 50<=use.sum()<=1600:return None
    pts=np.c_[col[use],row[use]]+offset
    pts=pts[np.argsort(np.arctan2(py[use],px[use]))]
    rays=np.c_[pts-[320,240],np.full(len(pts),f)]
    rays/=np.linalg.norm(rays,axis=1)[:,None]

    # Sample around the rim. Competing axes or sizes veto the measurement.
    sample=rays[np.linspace(0,len(pts)-1,24).round().astype(int)]
    a,b,c=sample[_TRIPLES]
    normal=np.cross(b-a,c-a)
    depth=np.linalg.norm(guess)
    length=np.linalg.norm(normal,axis=1)
    valid=length>.32*(radius/depth)**2
    n=normal[valid]/length[valid,None]
    n[n[:,2]<0]*=-1
    cos=(n*a[valid]).sum(1)
    sin=np.sqrt(np.maximum(0.,1.-cos*cos))
    plausible=(np.linalg.norm(n*depth-guess,axis=1)<.065)&(abs(depth*sin-radius)<.024)
    if not plausible.any():return None
    n,cos,sin=n[plausible],cos[plausible],sin[plausible]
    gap=(n@rays.T-cos[:,None])*(f/sin[:,None])
    votes=np.maximum(0.,1-(gap/1.5)**2).sum(1)
    best=votes.argmax()
    axis=n[best]
    alpha=np.arccos(cos[best])
    other=(np.linalg.norm(n-axis,axis=1)*depth>.018)|(abs(sin-sin[best])*depth>.014)
    if np.any(votes[other]>.91*votes[best]):return None
    for tol in (1.55,1.18,1.05):
        mask=f*abs(np.arccos(np.clip(rays@axis,-1.,1.))-alpha)<tol
        if mask.sum()<.7*np.pi*size:return None
        mean=rays[mask].mean(0)
        _,_,vh=np.linalg.svd(rays[mask]-mean,full_matrices=False)
        axis=vh[-1]
        if axis@mean<0:axis=-axis
        alpha=np.median(np.arccos(np.clip(rays[mask]@axis,-1.,1.)))
    if axis[2]<=.1:return None
    center=axis[:2]*f/axis[2]+[320,240]
    d=pts[mask]-center
    angles=np.arctan2(d[:,1],d[:,0])
    if len(np.unique((angles*24/np.pi).astype(int)))<30:return None
    directions=d/np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-8)
    if np.linalg.eigvalsh(np.cov(directions.T))[0]<.19:return None
    yy,xx=np.ogrid[:gray.shape[0],:gray.shape[1]]
    central=(xx+offset[0]-center[0])**2+(yy+offset[1]-center[1])**2<(.9*size)**2
    if not central.any():return None
    h,s,v=cv2.cvtColor(patch,cv2.COLOR_RGB2HSV)[central].T
    if top and np.mean((h>120)&(h<165)&(s>35)&(v>60))<.012:return None
    if np.mean((s<55)&(v>110))<.4:return None
    return axis,alpha,center


def _rig(cal):
    reg=cal['pooled']
    rotation=np.asarray(reg['rotation'])
    origin=rotation@ORIGIN+effective_translation(reg,ORIGIN)
    optical=rotation@ROT
    return ((np.array([0.,0.,1.8]),np.diag([1.,-1.,-1.])),
            (origin,optical),(origin+.12*optical[:,0],optical))


def _bearings(rgb,rig,expected,radius):
    views=[]
    for cam,(eye,rotation) in zip(_CAMERAS,rig):
        if cam not in rgb:return None
        view=_cone(rgb[cam],cam=='cam_overhead',rotation.T@(world(expected)-eye),radius)
        if view is None:return None
        views.append(view)
    _,left,right=views
    if abs(left[2][1]-right[2][1])>3 or not 15<left[2][0]-right[2][0]<90:return None
    if abs(np.sin(left[1])/left[0][2]-np.sin(right[1])/right[0][2])*SF>4:return None
    return views


def _center(rig,views,expected,radius):
    if views is None:return None
    eyes=np.array([eye for eye,_ in rig])
    rays=np.array([rotation@view[0] for (_,rotation),view in zip(rig,views)])
    mats=np.eye(3)-rays[:,:,None]*rays[:,None,:]
    if np.linalg.cond(sum(mats))>100:return None
    point=np.linalg.solve(sum(mats),sum(m@e for m,e in zip(mats,eyes)))
    if max(np.linalg.norm(m@(point-e)) for m,e in zip(mats,eyes))>.012:return None
    depth=((point-eyes)*rays).sum(1)
    sizes=depth*np.sin([view[1] for view in views])
    if min(depth)<=.1 or max(abs(sizes-radius))>.014:return None
    if np.linalg.norm(base(point)-expected)<.035:return base(point)
    return None


def supported_reference(rgb,cal,ball):
    """Freeze camera-local directions at the supported observation before approach."""
    rig=_rig(cal)
    views=_bearings(rgb,rig,ball[:3],ball[3])
    if _center(rig,views,ball[:3],ball[3]) is None:return None
    return ball[:3].copy(),views


def in_hands(rgb,cal,expected,radius,reference):
    """Measure twice with the same registration to remove a shared position bias."""
    if reference is None or cal is None:return None
    rig=_rig(cal)
    current=_center(rig,_bearings(rgb,rig,expected,radius),expected,radius)
    if current is None:return None
    origin,views=reference
    old=_center(rig,views,origin,radius)
    if old is None:return None
    corrected=origin+(current-old)
    if np.linalg.norm(corrected-expected)>=.035:return None
    return corrected,current
