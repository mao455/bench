"""Fit a sphere silhouette as a small circle of nominal unit camera rays."""
import cv2,numpy as np

def candidates(image,K=None,dist=None):
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);out=[]
    F=640*15./20.955
    for saturation in (170,205):
        mask=cv2.inRange(hsv,np.array([4,saturation,80]),np.array([34,255,255]))
        cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        for c in cs:
            area=cv2.contourArea(c)
            if not 45<area<110000 or len(c)<20:continue
            (u,v),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
            if not 3<r<180 or fill<.50:continue
            pix=c[:,0,:].astype(float)
            if K is None:
                rays=np.c_[(pix[:,0]-320)/F,-(pix[:,1]-240)/F,-np.ones(len(pix))]
            else:
                xy=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[xy,np.ones(len(xy))]
            rays/=np.linalg.norm(rays,axis=1)[:,None]
            mean=rays.mean(axis=0);_,_,V=np.linalg.svd(rays-mean,full_matrices=False);axis=V[-1]
            if axis@mean<0:axis=-axis
            angles=np.arccos(np.clip(rays@axis,-1,1));alpha=float(np.median(angles));scatter=float(np.sqrt(np.mean((angles-alpha)**2)))
            if not .02<alpha<.8 or scatter/alpha>.12:continue
            if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<4 for x in out):continue
            quality=float(max(0,1.-scatter/alpha))
            out.append(([float(u),float(v),float(r)],axis,alpha,quality))
    return sorted(out,key=lambda x:-x[-1])[:10]
