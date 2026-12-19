"""Supported neutral spheres without an overhead/table feature homography.

The measured stereo cap and local support ring validate each image silhouette.
Metric registration uses the original origin-centered transform convention.
"""
import cv2,numpy as np
from chromatic_circles import circles
from stereo_surface import StereoSurface,F,ORIGIN,ROT
from vision import BASE_R,BASE_T,base
from registration_transform import effective_translation
from b2d.lab.attempt27.support_consensus import register_consensus

class Observer:
    def __init__(self):self.surface=StereoSurface()
    def observe(self,obs,geometry,names,tick,calibration,anchor,radius=.021):
        cal=calibration
        if cal is None:return [],dict(domain='unknown',reason='no_consistent_static_camera_calibration')
        if anchor is None:return [],dict(domain='unknown',reason='no_current_ACT_search_prior')
        left=obs.rgb['cam_stereo_left'];right=obs.rgb['cam_stereo_right'];disparity=self.surface.matcher.compute(cv2.cvtColor(left,cv2.COLOR_RGB2GRAY),cv2.cvtColor(right,cv2.COLOR_RGB2GRAY)).astype(float)/16.
        yy,xx=np.indices(disparity.shape);valid=(disparity>10)&(disparity<90);depth=F*.12/np.maximum(disparity,1.)
        points=np.stack(((xx-320)*depth/F,(yy-240)*depth/F,depth),axis=-1);world=points@ROT.T+ORIGIN;hsv=cv2.cvtColor(left,cv2.COLOR_RGB2HSV)
        surface=(world,valid,None,hsv,None)
        world,valid,height,hsv,plane=surface;reg=cal['pooled'];R=np.array(reg['rotation']);T=effective_translation(reg,ORIGIN)
        world=world@R.T+T;support=float(cal['plane_corrected'][2]);height=world[:,:,2]-support
        origin=R@ORIGIN+T;camera_rotation=R@ROT;poses=geometry.poses(dict(zip(names,map(float,obs.q))));out=[];checks=[]
        proposals=circles(obs.rgb['cam_stereo_left'])
        for proposal in proposals:
            u,v,r=proposal['pixel'];ray=camera_rotation@np.array([(u-320)/F,(v-240)/F,1.])
            if abs(ray[2])<.1:continue
            depth=(support+radius-origin[2])/ray[2]
            if not .2<depth<2.:continue
            size=float(r*depth/F)
            if not .013<size<.030:continue
            W=origin+depth*ray;C=base(W)
            if np.linalg.norm(C)>1.1 or np.linalg.norm(C[:2]-np.asarray(anchor)[:2])>.15:continue
            x0=max(0,int(u-2.1*r-1));x1=min(640,int(u+2.1*r+2));y0=max(0,int(v-2.1*r-1));y1=min(480,int(v+2.1*r+2));yy,xx=np.mgrid[y0:y1,x0:x1];rho=np.hypot(xx-u,yy-v)/r;valid_roi=valid[y0:y1,x0:x1];core=(rho<=.6)&valid_roi;ring=(rho>=1.4)&(rho<=2.)&valid_roi
            if core.sum()<6 or ring.sum()<8:continue
            h=height[y0:y1,x0:x1];cap=float(np.median(h[core]));ring_height=float(np.median(h[ring]));residual=float(np.median(abs(np.linalg.norm(world[y0:y1,x0:x1][core]-W,axis=1)-radius)))
            accepted=.010<=cap-ring_height<=.060 and abs(ring_height)<=.012 and residual<=.012
            report=dict(pixel=proposal['pixel'],cap_height_m=cap,ring_height_m=ring_height,cap_above_ring_m=cap-ring_height,sphere_residual_m=residual,accepted=accepted)
            checks.append(report)
            if not accepted:continue
            robot_gap=float('inf')
            for i,name in enumerate(geometry.names):
                tf=poses[name];local=tf[:3,:3].T@(C-tf[:3,3]);lo,hi=geometry.bounds[i];robot_gap=min(robot_gap,float(np.linalg.norm(np.maximum(np.maximum(lo-local,local-hi),0)))-radius)
            if robot_gap<.012:report.update(accepted=False,reason='near_robot_volume');continue
            # Registration screens are empirical, so also retain their fit residual.
            uncertainty=float(cal['uncertainty_m'])+float(reg['median_robot_fit_mm'])/1000+residual+depth/F
            out.append(dict(center=C,radius=radius,pixel=proposal['pixel'],visual_radius_m=size,robot_gap_m=robot_gap,cap_check=report,uncertainty_m=uncertainty,score_m=residual+abs(size-radius),tick=tick,source='registered_stereo_supported_neutral_cap'))
        out.sort(key=lambda x:x['score_m']);unique=[]
        for item in out:
            if not any(np.linalg.norm(item['center']-prior['center'])<.015 for prior in unique):unique.append(item)
        status='unique_supported_hypothesis' if len(unique)==1 else 'ambiguous_supported_hypotheses' if unique else 'no_supported_sphere'
        return unique,dict(domain=status,calibration=cal,proposals=len(proposals),cap_checks=checks,scope='current stereo object observation in retained fixed-camera coordinates, conditioned on current ACT XY prior; not a possession or capture certificate')
