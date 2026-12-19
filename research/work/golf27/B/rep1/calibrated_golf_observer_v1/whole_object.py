"""Segment complete raised bodies before applying small-sphere appearance tests.

Unlike circle/cap proposals, height and color upper bounds cannot cut a large
body into small candidate fragments. Current RGB/q and fixed geometry only.
"""
import cv2,numpy as np
from scipy.optimize import least_squares
from stereo_surface import StereoSurface,ORIGIN
from registration_transform import effective_translation
from vision import BASE_R,BASE_T,base
from b2d.lab.attempt27.support_consensus import register_consensus

def components(height,valid):
    mask=np.uint8(valid&(height>.007))*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    return cv2.connectedComponentsWithStats(mask)

def small_body(points,heights):
    if len(points)<12:return False,dict(reason='too_few_body_points')
    lo,hi=np.quantile(points[:,:2],[.05,.95],axis=0);extent=hi-lo;top=float(np.quantile(heights,.95))
    valid=.015<float(max(extent))<.065 and .020<top<.065
    return valid,dict(reason='small_raised_body' if valid else 'whole_body_scale_mismatch',extent_xy_m=extent.tolist(),body_height_p95_m=top,points=len(points))

class Observer:
    def __init__(self):self.surface=StereoSurface()
    def observe(self,obs,geometry,names,tick,radius=.021):
        self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right']);surface=self.surface.last_surface
        if surface is None:return [],dict(domain='unknown',reason='no_stereo_support')
        cal=register_consensus(geometry,names,obs.q,surface,BASE_R,BASE_T,ORIGIN)
        if not cal.get('available'):return [],dict(domain='unknown',reason='registration_not_admitted',calibration=cal)
        world,valid,_,hsv,_=surface;reg=cal['pooled'];R=np.array(reg['rotation']);T=effective_translation(reg,ORIGIN);world=world@R.T+T;support=float(cal['plane_corrected'][2]);height=world[:,:,2]-support
        count,labels,stats,centroids=components(height,valid);out=[];checks=[];poses=geometry.poses(dict(zip(names,map(float,obs.q))))
        for label in range(1,count):
            mask=(labels==label)&valid&(height>.007);points=world[mask];ok,report=small_body(points,height[mask]);report['component']=label;checks.append(report)
            if not ok:continue
            w,h=stats[label,cv2.CC_STAT_WIDTH],stats[label,cv2.CC_STAT_HEIGHT]
            if min(w,h)<3 or max(w,h)/min(w,h)>2.:report.update(reason='noncompact_silhouette');continue
            color=np.median(hsv[mask],axis=0)
            if color[1]>110 or color[2]<50:report.update(reason='nonneutral_body');continue
            center=points[:,:2].mean(0);lo,hi=np.quantile(points[:,:2],[.05,.95],axis=0)
            def residual(x):return np.linalg.norm(points-np.r_[x,support+radius],axis=1)-radius
            fit=least_squares(residual,center,bounds=(lo-.02,hi+.02),loss='soft_l1',f_scale=.004,max_nfev=30);errors=abs(residual(fit.x));med=float(np.median(errors));p90=float(np.quantile(errors,.9));C=base(np.r_[fit.x,support+radius]);report.update(sphere_residual_median_m=med,sphere_residual_p90_m=p90)
            if med>.008 or p90>.018:report.update(reason='whole_body_not_spherical');continue
            gap=float('inf')
            for i,name in enumerate(geometry.names):
                tf=poses[name];local=tf[:3,:3].T@(C-tf[:3,3]);low,high=geometry.bounds[i];gap=min(gap,float(np.linalg.norm(np.maximum(np.maximum(low-local,local-high),0)))-radius)
            uncertainty=.008+reg['median_robot_fit_mm']/1000+med
            if gap<=uncertainty+.012:report.update(reason='robot_separation_not_robust');continue
            u,v=centroids[label];out.append(dict(center=C,radius=radius,pixel=[float(u),float(v),float(np.sqrt(stats[label,cv2.CC_STAT_AREA]/np.pi))],body=report,uncertainty_m=uncertainty,robot_gap_m=gap,source='complete_raised_neutral_body',tick=tick))
        domain='unique_supported_hypothesis' if len(out)==1 else 'ambiguous_supported_hypotheses' if out else 'no_supported_sphere'
        return out,dict(domain=domain,calibration=cal,components=count-1,body_checks=checks,scope='whole-body precontact hypothesis only; no temporal identity or controller admission')
