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
        if not -.08<C[2]<.7:continue
        delta=0 if previous is None else np.linalg.norm(C-previous)
        if delta>.16:continue
        out.append((fill-2*delta,C,[u,v,r]))
    if not out:return None
    fill,C,pix=max(out,key=lambda x:x[0]);return dict(center=C,radius=radius,pixel=pix,uncertainty=.025,fill=fill,source='fresh_wrist_silhouette_and_initial_visual_scale')

def circle_candidates(image,K=None,dist=None):
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);out=[]
    for saturation in (170,205):
        mask=cv2.inRange(hsv,np.array([4,saturation,80]),np.array([34,255,255]));contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            area=cv2.contourArea(c)
            if not 45<area<110000:continue
            (u,v),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
            if not 3<r<180 or fill<.65:continue
            if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<4 for x in out):continue
            if K is None:
                ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);alpha=np.arctan(r/F)
            else:
                pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];ray=rays[0];alpha=np.median(np.arccos(np.clip(rays[1:]@ray,-1,1)))
            out.append(([u,v,r],ray,float(alpha),float(fill)))
    return sorted(out,key=lambda x:-x[3])[:10]

def multiview(obs,q,robot,calibration,previous):
    views=[]
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
        cal=calibration[side];T=robot.pose(q,link)@np.array(cal['mount']);vv=[]
        for pix,ray,alpha,fill in circle_candidates(obs.rgb['cam_wrist_'+side],np.array(cal['K']),np.array(cal['dist'])):
            vv.append((T[:3,3],T[:3,:3]@ray,alpha,fill,pix,'wrist_'+side))
        views.append(vv)
    top=[]
    for pix,ray,alpha,fill in circle_candidates(obs.rgb['cam_overhead']):top.append((base([0,0,1.8]),BASE_R.T@ray,alpha,fill,pix,'overhead'))
    views.append(top);out=[]
    for i in range(len(views)):
        for j in range(i+1,len(views)):
            for o1,d1,a1,f1,p1,c1 in views[i]:
                for o2,d2,a2,f2,p2,c2 in views[j]:
                    if np.linalg.norm(np.cross(d1,d2))<.15:continue
                    z=np.linalg.lstsq(np.c_[d1,-d2],o2-o1,rcond=None)[0]
                    if min(z)<.05 or max(z)>2.:continue
                    x1=o1+z[0]*d1;x2=o2+z[1]*d2;gap=np.linalg.norm(x1-x2);C=(x1+x2)/2
                    if gap>.035 or not -.08<C[2]<.8:continue
                    radii=np.array([z[0]*np.sin(a1),z[1]*np.sin(a2)]);rad=np.mean(radii);spread=abs(radii[0]-radii[1]);move=0. if previous is None else np.linalg.norm(C-previous)
                    if not .025<rad<.075 or spread>.025 or move>.20:continue
                    score=gap+spread+.15*move-.005*(f1+f2)+(.005 if j==2 else 0.)
                    out.append((score,C,float(rad),float(gap),c1,c2,p1,p2))
    if not out:return None
    _,C,rad,gap,c1,c2,p1,p2=min(out,key=lambda x:x[0]);return dict(center=C,radius=rad,pixel=p1,uncertainty=.015+gap/2,fill=1.-gap,source='triangulated_'+c1+'_'+c2,ray_gap=gap)

_orange_blob=orange
def orange(image,previous=None,radius=None):
    found=_orange_blob(image,previous,radius)
    if found is not None:return found
    # A connected color region is insufficient on similarly colored textures.
    # Use circular boundary evidence relative to interior texture, never position.
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    circles=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,30,param1=100,param2=23,minRadius=8,maxRadius=40)
    if circles is None:return None
    grad=np.hypot(cv2.Sobel(gray,cv2.CV_32F,1,0),cv2.Sobel(gray,cv2.CV_32F,0,1));out=[]
    for u,v,rp in circles[0]:
        x0=max(0,int(u-1.3*rp-3));x1=min(640,int(u+1.3*rp+4));y0=max(0,int(v-1.3*rp-3));y1=min(480,int(v+1.3*rp+4))
        yy,xx=np.ogrid[y0:y1,x0:x1];rho=np.sqrt((xx-u)**2+(yy-v)**2);inner=rho<.65*rp;boundary=abs(rho-rp)<2.5
        patch=hsv[y0:y1,x0:x1];color=(patch[:,:,0]>=4)&(patch[:,:,0]<=35)&(patch[:,:,1]>=120)&(patch[:,:,2]>80)
        fraction=float(np.mean(color[inner]));ratio=float(np.mean(grad[y0:y1,x0:x1][boundary])/(5+np.mean(grad[y0:y1,x0:x1][inner])))
        if fraction<.80 or ratio<2.5:continue
        r=float(rp*1.05/(F+rp)) if radius is None else radius;depth=1.05-r if radius is None else r*F/rp
        C=base([(float(u)-320)*depth/F,-(float(v)-240)*depth/F,1.8-depth]);move=0 if previous is None else float(np.linalg.norm(C-previous))
        if not -.08<C[2]<.8 or move>.3:continue
        out.append((ratio-2*move,C,r,[float(u),float(v),float(rp)],ratio))
    if not out:return None
    _,C,r,pix,ratio=max(out,key=lambda x:x[0]);return dict(center=C,radius=r,pixel=pix,fill=1.,uncertainty=.05 if radius is None else .025,source='circular_boundary_over_interior_texture',edge_texture_ratio=ratio)


def wrist_ball(image,T,K,dist,radius,previous):
    """Shared color-threshold proposals avoid a merged low-saturation region."""
    out=[]
    for pix,ray,alpha,fill in circle_candidates(image,K,dist):
        if not .02<alpha<1.1:continue
        C=T[:3,3]+T[:3,:3]@ray*radius/np.sin(alpha)
        if not -.08<C[2]<.7:continue
        delta=0. if previous is None else np.linalg.norm(C-previous)
        if delta>.20:continue
        out.append((fill-2*delta,C,pix,fill))
    if not out:return None
    _,C,pix,fill=max(out,key=lambda x:x[0])
    return dict(center=C,radius=radius,pixel=pix,uncertainty=.025,fill=fill,source='multi_threshold_wrist_silhouette')


boundary_frame_evidence = []
_color_circle_candidates = circle_candidates
def circle_candidates(image,K=None,dist=None):
    original=_color_circle_candidates(image,K,dist)
    if K is None:return original
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    grad=np.hypot(cv2.Sobel(gray,cv2.CV_32F,1,0),cv2.Sobel(gray,cv2.CV_32F,0,1))
    circles=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,20,param1=100,param2=25,minRadius=6,maxRadius=140)
    if circles is None:return original
    out=list(original)
    for u,v,r in circles[0]:
        if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<4 for x in out):continue
        x0=max(0,int(u-r-4));x1=min(image.shape[1],int(u+r+5));y0=max(0,int(v-r-4));y1=min(image.shape[0],int(v+r+5))
        yy,xx=np.ogrid[y0:y1,x0:x1];rho=np.sqrt((xx-u)**2+(yy-v)**2);inside=rho<.65*r;boundary=abs(rho-r)<2.5
        if inside.sum()<10 or boundary.sum()<10:continue
        patch=hsv[y0:y1,x0:x1];color=(patch[:,:,0]>=4)&(patch[:,:,0]<=35)&(patch[:,:,1]>=120)&(patch[:,:,2]>80)
        fraction=float(color[inside].mean());ratio=float(grad[y0:y1,x0:x1][boundary].mean()/(5+grad[y0:y1,x0:x1][inside].mean()))
        if fraction<.80 or ratio<2.5:continue
        pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float)
        rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None]
        alpha=np.median(np.arccos(np.clip(rays[1:]@rays[0],-1,1)))
        out.append(([float(u),float(v),float(r)],rays[0],float(alpha),min(.99,.80+.02*ratio)))
        boundary_frame_evidence.append(dict(pixel=[float(u),float(v),float(r)],boundary_ratio=ratio,orange_fraction=fraction))
    return sorted(out,key=lambda x:-x[3])[:10]


_unbounded_wrist_ball = wrist_ball
def wrist_ball(image,T,K,dist,radius,previous):
    old=_unbounded_wrist_ball(image,T,K,dist,radius,previous)
    if old is not None or previous is None:return old
    pc=T[:3,:3].T@(previous-T[:3,3]);distance=np.linalg.norm(pc)
    if distance<2*radius or pc[2]<=0:return None
    ray=pc/distance;axis=np.array([1.,0.,0.]) if abs(ray[0])<.8 else np.array([0.,1.,0.]);e1=np.cross(ray,axis);e1/=np.linalg.norm(e1);e2=np.cross(ray,e1);alpha=np.arcsin(radius/distance)
    directions=np.array([ray]+[np.cos(alpha)*ray+np.sin(alpha)*e for e in [e1,-e1,e2,-e2]])
    pixels=cv2.fisheye.projectPoints(directions.reshape(1,-1,3),np.zeros(3),np.zeros(3),K,dist)[0].reshape(-1,2);expected=pixels[0];rp=float(np.median(np.linalg.norm(pixels[1:]-expected,axis=1)))
    if not 5<rp<130:return None
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);grad=np.hypot(cv2.Sobel(gray,cv2.CV_32F,1,0),cv2.Sobel(gray,cv2.CV_32F,0,1))
    circles=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,20,param1=100,param2=25,minRadius=max(6,int(.6*rp)),maxRadius=min(140,int(1.5*rp)))
    out=[]
    for u,v,r in circles[0] if circles is not None else []:
        if np.linalg.norm(np.array([u,v])-expected)>max(50,3*rp):continue
        x0=max(0,int(u-r-4));x1=min(image.shape[1],int(u+r+5));y0=max(0,int(v-r-4));y1=min(image.shape[0],int(v+r+5));yy,xx=np.ogrid[y0:y1,x0:x1];rho=np.sqrt((xx-u)**2+(yy-v)**2);inside=rho<.65*r;boundary=abs(rho-r)<2.5
        if inside.sum()<10 or boundary.sum()<10:continue
        patch=hsv[y0:y1,x0:x1];color=(patch[:,:,0]>=4)&(patch[:,:,0]<=35)&(patch[:,:,1]>=120)&(patch[:,:,2]>80);fraction=float(color[inside].mean());ratio=float(grad[y0:y1,x0:x1][boundary].mean()/(5+grad[y0:y1,x0:x1][inside].mean()))
        if fraction<.80 or ratio<2.5:continue
        pix=np.array([[u,v],[u-r,v],[u+r,v],[u,v-r],[u,v+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];a=np.median(np.arccos(np.clip(rays[1:]@rays[0],-1,1)))
        if not .02<a<1.1:continue
        C=T[:3,3]+T[:3,:3]@rays[0]*radius/np.sin(a);delta=float(np.linalg.norm(C-previous))
        if not -.08<C[2]<.7 or delta>.20:continue
        out.append((ratio-5*delta,C,[float(u),float(v),float(r)],ratio))
    if not out:return None
    _,C,pix,ratio=max(out,key=lambda x:x[0]);boundary_frame_evidence.append(dict(pixel=pix,boundary_ratio=ratio,expected_radius_px=rp,search='legal prior projected scale'))
    return dict(center=C,radius=radius,pixel=pix,uncertainty=.035,fill=.98,source='projected_scale_wrist_boundary')
