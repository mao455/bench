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
    return sorted(out,key=lambda x:-x[3])[:25]

def locate(obs,q,robot,calibration,previous=None):
    views=[]
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
        cal=calibration[side];T=robot.pose(q,link)@np.array(cal['mount']);vv=[]
        for pix,ray,alpha,fill in circles(obs.rgb['cam_wrist_'+side],np.array(cal['K']),np.array(cal['dist'])):vv.append((T[:3,3],T[:3,:3]@ray,alpha,fill,pix,'wrist_'+side))
        views.append(vv)
    views.append([(base([0,0,1.8]),BASE_R.T@ray,alpha,fill,pix,'overhead') for pix,ray,alpha,fill in circles(obs.rgb['cam_overhead'])]);out=[]
    for i in range(len(views)):
        for j in range(i+1,len(views)):
            for o1,d1,a1,f1,p1,c1 in views[i]:
                for o2,d2,a2,f2,p2,c2 in views[j]:
                    if np.linalg.norm(np.cross(d1,d2))<.15:continue
                    z=np.linalg.lstsq(np.c_[d1,-d2],o2-o1,rcond=None)[0]
                    if min(z)<.04 or max(z)>2:continue
                    x1=o1+z[0]*d1;x2=o2+z[1]*d2;gap=np.linalg.norm(x1-x2);C=(x1+x2)/2
                    if gap>.025 or not -.10<C[2]<.65:continue
                    radii=np.array([z[0]*np.sin(a1),z[1]*np.sin(a2)]);rad=np.mean(radii);spread=abs(radii[0]-radii[1]);move=0 if previous is None else np.linalg.norm(C-previous)
                    if not .008<rad<.030 or spread>.012 or move>.12:continue
                    score=gap+spread+.3*move-.005*(f1+f2)
                    out.append((score,C,rad,gap,c1,c2,p1,p2))
    if not out:return None
    _,C,rad,gap,c1,c2,p1,p2=min(out,key=lambda x:x[0]);return dict(center=C,radius=float(rad),ray_gap=float(gap),views=[c1,c2],pixels=[p1,p2],uncertainty_m=.015+gap/2)

def orange(image,previous=None,radius=None):
    out=[]
    for pix,ray,alpha,fill in circles(image):
        u,v,r=pix
        if not 3<r<18:continue
        depth=1.05 if radius is None else radius/np.tan(alpha);C=base(np.array([0.,0.,1.8])+depth*ray/abs(ray[2]))
        if not -.10<C[2]<.65:continue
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

def multiview(obs,q,robot,calibration,previous):
    d=locate(obs,q,robot,calibration,previous)
    if d is None:return None
    return dict(center=d['center'],radius=d['radius'],pixel=d['pixels'][0],fill=1.-d['ray_gap'],uncertainty=d['uncertainty_m'],source='small_white_sphere_multiview',ray_gap=d['ray_gap'])
from vision import box
