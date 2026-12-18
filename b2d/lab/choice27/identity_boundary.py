"""Legal RGB/encoder-only identity evidence; no recording, score or native state imports."""

import cv2

import numpy as np

def proposals(image):
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    out=[]
    for sigma in (1.,2.,3.):
        smooth=cv2.GaussianBlur(gray,(0,0),sigma)
        gx=cv2.Sobel(smooth,cv2.CV_32F,1,0);gy=cv2.Sobel(smooth,cv2.CV_32F,0,1)
        circles=cv2.HoughCircles(smooth,cv2.HOUGH_GRADIENT,1,8,param1=70,param2=12,minRadius=5,maxRadius=16)
        if circles is None:continue
        for u,v,r in circles[0]:
            u,v,r=map(float,(u,v,r))
            if not (2*r<u<image.shape[1]-2*r and 2*r<v<image.shape[0]-2*r):continue
            yy,xx=np.ogrid[int(v-2*r):int(v+2*r)+1,int(u-2*r):int(u+2*r)+1]
            rho=np.hypot(xx-u,yy-v);inner=rho<.6*r;ring=(rho>1.2*r)&(rho<1.7*r)
            patch=gray[yy.min():yy.max()+1,xx.min():xx.max()+1]
            hp=hsv[yy.min():yy.max()+1,xx.min():xx.max()+1]
            white=float(np.mean(((hp[:,:,1]<100)&(hp[:,:,2]>85))[inner]))
            if white<.85:continue
            theta=np.arange(48)*2*np.pi/48;cx=np.cos(theta);sy=np.sin(theta)
            us=np.round(u+r*cx).astype(int);vs=np.round(v+r*sy).astype(int)
            dx=gx[vs,us];dy=gy[vs,us];mag=np.hypot(dx,dy)
            inward=-(dx*cx+dy*sy);coherence=float(np.sum(abs(inward))/max(1.,np.sum(mag)))
            inward_fraction=float(np.mean(inward>8));coverage=float(np.mean(abs(inward)>8))
            contrast=float(np.mean(patch[inner])-np.mean(patch[ring]));texture=float(np.std(patch[inner]))
            score=coherence*coverage/(1+texture/20)
            out.append(dict(pixel=[u,v,r],sigma=sigma,white=white,radial_coherence=coherence,edge_coverage=coverage,inward_fraction=inward_fraction,interior_std=texture,inner_minus_outer=contrast,score=score))
    return sorted(out,key=lambda d:-d['score'])

def robot_mask(g,poses,shape):
    F=640*15/20.955;R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);mask=np.zeros(shape[:2],np.uint8)
    for name,(vertices,_) in zip(g.names,g.meshes):
        p=poses[name];world=(vertices@p[:3,:3].T+p[:3,3])@R.T+T;depth=1.8-world[:,2]
        if np.any(depth<.05):continue
        uv=np.c_[320+F*world[:,0]/depth,240-F*world[:,1]/depth]
        cv2.fillConvexPoly(mask,cv2.convexHull(np.round(uv).astype(np.int32)),255)
    return cv2.dilate(mask,np.ones((5,5),np.uint8))


def screen(image, geometry, poses, plane):
    """Fixed development hypothesis; returns evidence, not a possession verdict."""
    F=640*15/20.955;R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
    raw=proposals(image);mask=robot_mask(geometry,poses,image.shape);kept=[];candidates=[];decisions=[]
    for d in raw:
        u,v,r=d['pixel'];reason='accepted'
        if d['score']<.55:reason='radial_texture_score_below_threshold'
        elif mask[round(v),round(u)]:reason='inside_nominal_robot_silhouette'
        elif any(np.linalg.norm(np.array([u,v])-np.array(x[:2]))<4 for x in kept):reason='duplicate_pixel'
        if reason!='accepted':decisions.append(dict(d,reason=reason));continue
        kept.append(d['pixel'])
        if plane is None:decisions.append(dict(d,reason='support_unknown'));continue
        ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);div=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
        if abs(div)<.1:decisions.append(dict(d,reason='support_ray_degenerate'));continue
        depth=(plane[2]+.021-1.8)/div;size=r*depth/F;C=R.T@(np.array([0.,0.,1.8])+depth*ray-T)
        if not .1<depth<2 or not .014<size<.030 or np.linalg.norm(C)>1.10:reason='original_support_size_or_reach_band'
        elif any(np.linalg.norm(C-np.asarray(x['center']))<.012 for x in candidates):reason='duplicate_center'
        else:candidates.append(dict(center=C.tolist(),pixel=d['pixel'],radius_m=float(size),fill=d['score']))
        decisions.append(dict(d,reason=reason))
    return candidates,decisions


def comparison(old,new):
    distance=None if old is None or new is None else float(np.linalg.norm(np.asarray(old['center'])-np.asarray(new['center']))*1000)
    condition='both_missing' if old is None and new is None else 'old_only' if new is None else 'shape_only' if old is None else 'disagree' if distance>15 else 'agree'
    return dict(condition=condition,center_difference_mm=distance,comparison_band_mm=15.,identity_certified=False,G_forecast=None,
                prediction='Shape method substitutes/abstains before original consumers; ACT alternative does not transfer supported-capture ownership. Neither predicts held state.')
