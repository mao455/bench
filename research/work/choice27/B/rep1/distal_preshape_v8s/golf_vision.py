"""Small low-saturation sphere hypotheses from current RGB and nominal cameras only."""
import cv2,numpy as np
from vision import F,base,BASE_R

def circles(image,K=None,dist=None):
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);out=[]
    for sat,value in ((70,140),(110,170)):
        mask=cv2.inRange(hsv,np.array([0,0,value]),np.array([179,sat,255]));cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for c in cs:
            area=cv2.contourArea(c)
            if not 8<area<4000:continue
            (u,v),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
            if not 2<r<42 or fill<.68:continue
            if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<3 for x in out):continue
            if K is None:
                ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);alpha=np.arctan(r/F)
            else:
                pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];ray=rays[0];alpha=np.median(np.arccos(np.clip(rays[1:]@ray,-1,1)))
            out.append(([u,v,r],ray,float(alpha),float(fill)))
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);grad=np.hypot(cv2.Sobel(gray,cv2.CV_32F,1,0),cv2.Sobel(gray,cv2.CV_32F,0,1))
    found=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,12,param1=90,param2=18,minRadius=4,maxRadius=65)
    if found is not None:
        for u,v,r in found[0]:
            if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<4 for x in out):continue
            x0=max(0,int(u-1.3*r-2));x1=min(640,int(u+1.3*r+3));y0=max(0,int(v-1.3*r-2));y1=min(480,int(v+1.3*r+3));yy,xx=np.ogrid[y0:y1,x0:x1];rho=np.sqrt((xx-u)**2+(yy-v)**2);inside=rho<.55*r;edge=abs(rho-r)<1.8;patch=hsv[y0:y1,x0:x1]
            if not np.any(inside) or not np.any(edge):continue
            white=float(np.mean(((patch[:,:,1]<100)&(patch[:,:,2]>85))[inside]));contrast=float(np.mean(grad[y0:y1,x0:x1][edge])/(5+np.mean(grad[y0:y1,x0:x1][inside])))
            if white<.85 or contrast<1.8:continue
            if K is None:
                ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);alpha=np.arctan(r/F)
            else:
                pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];ray=rays[0];alpha=np.median(np.arccos(np.clip(rays[1:]@ray,-1,1)))
            out.append(([float(u),float(v),float(r)],ray,float(alpha),min(.92,.7+.04*contrast)))
    return sorted(out,key=lambda x:-x[3])

def ray_locate(obs,q,robot,calibration,previous=None):
    views=[]
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
        cal=calibration[side];T=robot.pose(q,link)@np.array(cal['mount']);vv=[]
        for pix,ray,alpha,fill in circles(obs.rgb['cam_wrist_'+side],np.array(cal['K']),np.array(cal['dist'])):vv.append((T[:3,3],T[:3,:3]@ray,alpha,fill,pix,'wrist_'+side))
        views.append(vv)
    views.append([(base([0,0,1.8]),BASE_R.T@ray,alpha,fill,pix,'overhead') for pix,ray,alpha,fill in circles(obs.rgb['cam_overhead'])]);out=[]
    for i in range(len(views)):
        for j in range(i+1,len(views)):
            if not views[i] or not views[j]:continue
            A,B=views[i],views[j];o1=np.array([x[0] for x in A]);o2=np.array([x[0] for x in B]);d1=np.array([x[1] for x in A]);d2=np.array([x[1] for x in B]);w=o2[None,:,:]-o1[:,None,:];dot=d1@d2.T;den=1-dot**2
            aa=np.einsum('ik,ijk->ij',d1,w);cc=np.einsum('jk,ijk->ij',d2,w);safe=np.maximum(den,1e-9);z1=(aa-dot*cc)/safe;z2=(dot*aa-cc)/safe;x1=o1[:,None,:]+z1[:,:,None]*d1[:,None,:];x2=o2[None,:,:]+z2[:,:,None]*d2[None,:,:];C=(x1+x2)/2;gap=np.linalg.norm(x1-x2,axis=2)
            r1=z1*np.sin(np.array([x[2] for x in A]))[:,None];r2=z2*np.sin(np.array([x[2] for x in B]))[None,:];radius=(r1+r2)/2;spread=abs(r1-r2);move=np.zeros_like(radius) if previous is None else np.linalg.norm(C-previous,axis=2)
            valid=(den>.15**2)&(z1>.04)&(z2>.04)&(z1<2)&(z2<2)&(gap<.025)&(C[:,:,2]>-.10)&(C[:,:,2]<.65)&(np.linalg.norm(C,axis=2)<1.10)&(radius>.014)&(radius<.026)&(spread<.012)&(move<.12)
            if previous is None:valid&=C[:,:,2]<.12
            fill=np.array([x[3] for x in A])[:,None]+np.array([x[3] for x in B])[None,:];score=gap+spread+.3*move-.005*fill;score[~valid]=np.inf
            if not np.any(valid):continue
            ai,bi=np.unravel_index(np.argmin(score),score.shape);out.append((float(score[ai,bi]),C[ai,bi],float(radius[ai,bi]),float(gap[ai,bi]),A[ai][5],B[bi][5],A[ai][4],B[bi][4]))

    if not out:return None
    _,C,rad,gap,c1,c2,p1,p2=min(out,key=lambda x:x[0]);return dict(center=C,radius=float(rad),ray_gap=float(gap),views=[c1,c2],pixels=[p1,p2],uncertainty_m=.015+gap/2)

def orange(image,previous=None,radius=None):
    out=[]
    for pix,ray,alpha,fill in circles(image):
        u,v,r=pix
        if not 3<r<18:continue
        depth=1.05 if radius is None else radius/np.tan(alpha);C=base(np.array([0.,0.,1.8])+depth*ray/abs(ray[2]))
        if not -.10<C[2]<.65 or np.linalg.norm(C)>1.10:continue
        move=0 if previous is None else np.linalg.norm(C-previous)
        if move>.15:continue
        out.append((fill-2*move,C,float(r*depth/F),pix))
    if not out:return None
    fill,C,r,pix=max(out,key=lambda x:x[0]);return dict(center=C,radius=r,pixel=pix,fill=fill,source='small_white_sphere_overhead',uncertainty=.03)

def wrist_ball(image,T,K,dist,radius,previous):
    out=[]
    for pix,ray,alpha,fill in circles(image,K,dist):
        if not .015<alpha<.9:continue
        C=T[:3,3]+T[:3,:3]@ray*radius/np.sin(alpha);move=0 if previous is None else np.linalg.norm(C-previous)
        if not -.10<C[2]<.65 or move>.12:continue
        out.append((fill-3*move,C,pix))
    if not out:return None
    fill,C,pix=max(out,key=lambda x:x[0]);return dict(center=C,radius=radius,pixel=pix,fill=fill,source='small_white_sphere_wrist',uncertainty=.025)

def multiview(obs,q,robot,calibration,previous,phase='observe'):
    d=locate(obs,q,robot,calibration,previous,phase)
    if d is None:return None
    return dict(center=d['center'],radius=d['radius'],pixel=d['pixels'][0],fill=1.-d['ray_gap'],uncertainty=d['uncertainty_m'],source='small_white_sphere_multiview',ray_gap=d['ray_gap'])
from vision import box

from support_sphere import SupportSphere
_support=None
def locate(obs,q,robot,calibration,previous=None,phase='observe'):
    global _support
    if phase in ('observe','clearance','approach','descend','retry_open','inspect_raise'):
        if _support is None:_support=SupportSphere()
        d=_support.locate(obs,circles,previous)
        if d is not None:return d
    return ray_locate(obs,q,robot,calibration,previous)
