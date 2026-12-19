"""Current wrist RGB sphere silhouettes in the nominal moving camera frame.

The mount comes from the published Wuji configuration, not recorded extrinsics.
Mount jitter remains unknown and is propagated as an uncertainty component.
"""
import cv2,fcl
import numpy as np
from scipy.spatial.transform import Rotation
from chromatic_circles import neutral_contours


def sphere_from_contour(points,K,D,radius):
    pixels=np.asarray(points,float).reshape(-1,1,2)
    if len(pixels)<8:return None
    undistorted=cv2.fisheye.undistortPoints(pixels,np.asarray(K,float),np.asarray(D,float)).reshape(-1,2);rays=np.c_[undistorted,np.ones(len(pixels))];rays/=np.linalg.norm(rays,axis=1)[:,None]
    if not np.isfinite(rays).all():return None
    mean=rays.mean(0);_,_,V=np.linalg.svd(rays-mean,full_matrices=False);axis=V[-1]
    if axis@mean<0:axis=-axis
    angles=np.arccos(np.clip(rays@axis,-1,1));alpha=float(np.median(angles))
    if not .015<alpha<.40:return None
    distance=radius/np.sin(alpha);error=float(np.quantile(abs(angles-alpha),.9));center=axis*distance
    return dict(center_camera_m=center,angular_radius_rad=alpha,angular_residual_rad=error,range_m=float(distance),radius_m=radius)


def observe(obs,robot,geometry,names,prior,anchor,support_z,radius=.021):
    if anchor is None or support_z is None:return [],dict(reason='missing_current_search_prior_or_support')
    camera=prior['camera'];image=obs.rgb['cam_wrist_right'];K=np.array(camera['fisheye_camera_matrix']);D=np.array(camera['fisheye_distortion_coefficients']);gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);edges=cv2.Canny(gray,40,110);contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);extra=neutral_contours(image);edge_reports=dict(source='stable_gray_regions',count=len(extra));contours=list(contours)+extra;named=dict(zip(names,map(float,obs.q)));parent=robot.pose(named,camera['parent_link']);mount=np.eye(4);mount[:3,:3]=Rotation.from_euler('xyz',camera['offset_rpy']).as_matrix();mount[:3,3]=camera['offset_xyz'];T=parent@mount;poses=geometry.poses(named);hypotheses=[];checks=[]
    for contour in contours:
        if len(contour)<12:continue
        area=cv2.contourArea(contour)
        if not 25<area<7000:continue
        x,y,w,h=cv2.boundingRect(contour)
        if min(w,h)<5 or max(w,h)/min(w,h)>2.5 or x<3 or y<3 or x+w>=637 or y+h>=477:continue
        if area/(w*h)<.45:continue
        mask=np.zeros(image.shape[:2],np.uint8);cv2.drawContours(mask,[contour],-1,255,-1);values=hsv[mask>0]
        if np.median(values[:,1])>105 or np.median(values[:,2])<90:continue
        fit=sphere_from_contour(contour,K,D,radius)
        if fit is None or fit['angular_residual_rad']>.010 or not .07<fit['range_m']<1.2:continue
        C=T[:3,:3]@fit['center_camera_m']+T[:3,3];support_error=abs(float(C[2]-support_z-radius));prior_distance=float(np.linalg.norm(C[:2]-np.asarray(anchor)[:2]));accepted=support_error<=.025 and prior_distance<=.15
        report=dict(pixel_bounds=[x,y,w,h],support_error_m=support_error,ACT_prior_distance_m=prior_distance,angular_residual_rad=fit['angular_residual_rad'],accepted=bool(accepted));checks.append(report)
        if not accepted:continue
        gap=float('inf')
        for i,name in enumerate(geometry.names):
            P=poses[name];local=P[:3,:3].T@(C-P[:3,3]);lo,hi=geometry.bounds[i];gap=min(gap,float(np.linalg.norm(np.maximum(np.maximum(lo-local,local-hi),0)))-radius)
        # This entry observer intentionally abstains when target and robot cannot
        # be separated. Possession needs a different, measured-relative gate.
        mount_uncertainty=np.sqrt(3)*.005+fit['range_m']*np.sqrt(3)*np.deg2rad(1.)
        inner=fcl.CollisionObject(fcl.Sphere(max(.005,radius-.008)),fcl.Transform(np.eye(3),C));intersections=[]
        for i,name in enumerate(geometry.names):
            P=poses[name];obj=fcl.CollisionObject(geometry.models[i],fcl.Transform(P[:3,:3],P[:3,3]));overlap=fcl.CollisionResult();fcl.collide(inner,obj,fcl.CollisionRequest(),overlap)
            if overlap.is_collision:intersections.append(name)
        if intersections:report.update(accepted=False,reason='sphere_core_intersects_robot',links=intersections);continue
        if np.linalg.norm(C-np.asarray(anchor))>.035:report.update(accepted=False,reason='not_current_capture_cavity');continue
        angular_error=max(fit['angular_residual_rad'],1.5/float(K[0,0]));range_error=float(radius*abs(np.cos(fit['angular_radius_rad']))/np.sin(fit['angular_radius_rad'])**2*angular_error)
        hypotheses.append(dict(center=C.tolist(),radius=radius,source='nominal_wrist_fisheye_sphere',support_error_m=support_error,angular_residual_rad=fit['angular_residual_rad'],range_m=fit['range_m'],mount_uncertainty_m=float(mount_uncertainty),silhouette_range_uncertainty_m=range_error,uncertainty_m=range_error+float(mount_uncertainty),robot_gap_m=gap,pixel_bounds=[x,y,w,h],score=fit['angular_residual_rad']))
    hypotheses.sort(key=lambda r:r['score']);unique=[]
    for r in hypotheses:
        if not any(np.linalg.norm(np.array(r['center'])-x['center'])<.012 for x in unique):unique.append(r)
    return unique,dict(reason='unique_current_wrist_sphere' if len(unique)==1 else 'ambiguous_or_unobserved',checks=checks,edge_proposals=edge_reports,scope='known sphere radius and nominal camera mount; 5mm/axis and1deg/axis randomization unobserved, no actual extrinsics or object truth')
