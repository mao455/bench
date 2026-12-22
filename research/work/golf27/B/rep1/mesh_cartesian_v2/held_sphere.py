"""Current wrist RGB sphere silhouettes in the nominal moving camera frame.

The mount comes from the published Wuji configuration, not recorded extrinsics.
Supported bearing is an explicit pre-contact mode; lift witnesses use raw range.
Mount jitter remains unknown and is propagated as an uncertainty component.
"""
from itertools import combinations

import cv2,fcl
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from chromatic_circles import neutral_contours,texture_circles
from wrist_support import sphere_from_contour


def partial_rims(image,pixel,expected_radius):
    """Fit current outward image edges when fingers split the closed contour.

    The cavity provides finite search proposals only. Every fit needs at least
    half a circumference of observed edges, distributed over three quadrants.
    The measured cone, core-robot and relative-cavity checks remain downstream.
    """
    gray=cv2.GaussianBlur(cv2.cvtColor(image,cv2.COLOR_RGB2GRAY),(3,3),.5).astype(float)
    gx=cv2.Sobel(gray,cv2.CV_64F,1,0);gy=cv2.Sobel(gray,cv2.CV_64F,0,1)
    theta=np.linspace(0,2*np.pi,96,endpoint=False);directions=np.c_[np.cos(theta),np.sin(theta)]
    candidates=[np.r_[pixel+[dx,dy],expected_radius+dr]
        for dx in (-8.,-4.,0.,4.,8.) for dy in (-8.,-4.,0.,4.,8.) for dr in (-2.,0.,2.)]
    circles=cv2.HoughCircles(gray.astype(np.uint8),cv2.HOUGH_GRADIENT,1,4,param1=70,param2=12,
        minRadius=max(10,int(expected_radius*.6)),maxRadius=min(60,int(expected_radius*1.5)))
    if circles is not None:
        nearby=sorted((v for v in circles[0] if np.linalg.norm(v[:2]-pixel)<55),key=lambda v:np.linalg.norm(v[:2]-pixel))[:32]
        candidates.extend(np.asarray(v,float) for v in nearby)
    out=[];height,width=image.shape[:2]
    for initial in candidates:
        fitted=np.asarray(initial,float);best_fit=None
        for _ in range(3):
            choices=fitted[:2]+directions[:,None,:]*(fitted[2]+np.linspace(-3,3,13))[None,:,None]
            px=np.rint(choices[:,:,0]).astype(int);py=np.rint(choices[:,:,1]).astype(int)
            if px.min()<2 or px.max()>=width-2 or py.min()<2 or py.max()>=height-2:break
            dot=gx[py,px]*directions[:,None,0]+gy[py,px]*directions[:,None,1]
            magnitude=np.hypot(gx[py,px],gy[py,px]);valid=(dot>25)&(dot>.75*magnitude)
            selected=np.argmax(np.where(valid,dot,0),axis=1);keep=np.any(valid,axis=1)
            points=choices[np.arange(len(directions)),selected]
            if keep.sum()<45:break
            fit=least_squares(lambda c:np.linalg.norm(points[keep]-c[:2],axis=1)-c[2],fitted,
                bounds=([initial[0]-4,initial[1]-4,max(7,initial[2]-4)],
                    [initial[0]+4,initial[1]+4,initial[2]+4]),loss='huber',f_scale=1.,max_nfev=30)
            fitted=fit.x
            if keep.sum()<48:continue
            quadrants=[int(keep[j*24:(j+1)*24].sum()) for j in range(4)]
            if sum(count>=8 for count in quadrants)<3:continue
            residual=float(np.quantile(abs(np.linalg.norm(points[keep]-fitted[:2],axis=1)-fitted[2]),.9))
            if residual>1.5:continue
            row=dict(pixel=fitted.tolist(),boundary=points[keep].astype(np.float32).reshape(-1,1,2),
                coverage=float(keep.mean()),quadrants=quadrants,residual_px=residual)
            if best_fit is None or (row['coverage'],-row['residual_px'])>(best_fit['coverage'],-best_fit['residual_px']):best_fit=row
        if best_fit is None:continue
        fitted=np.asarray(best_fit['pixel'])
        if any(np.linalg.norm(fitted[:2]-item['pixel'][:2])<1 and abs(fitted[2]-item['pixel'][2])<1 for item in out):continue
        out.append(best_fit)
    return out


def continuation_rim(image,pixel,radius,sigma=.7,warm=False):
    """Fit a new boundary on current pixels. The prior only seeds the search.

    Subpixel gradient centroids work across thin arc fragments. Reject poorly
    conditioned arcs even when a local fit has a small radial residual.
    """
    # Near the container the red-brown wall can match the ball in luma.
    # Increase the warm background contrast on the current pixels only.
    channel=(np.clip(2*image[:,:,0].astype(np.int16)-image[:,:,2],0,255).astype(np.uint8)
             if warm else cv2.cvtColor(image,cv2.COLOR_RGB2GRAY))
    gray=cv2.GaussianBlur(channel,(3,3),sigma).astype(np.float32)
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0)
    gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
    angles=np.arange(120)*(np.pi/60)
    rays=np.c_[np.cos(angles),np.sin(angles)]
    offsets=np.arange(-5,5.01,.5)
    fitted=np.r_[pixel,radius]
    def sample(data,xy):
        return cv2.remap(data,xy.astype(np.float32),None,cv2.INTER_LINEAR)
    for i in range(4):
        coords=fitted[:2]+rays[:,None,:]*(fitted[2]+offsets[None,:,None])
        if np.any(coords<2) or np.any(coords>=np.array(gray.shape[::-1])-2):return None
        x=sample(gx,coords);y=sample(gy,coords)
        dot=x*rays[:,0,None]+y*rays[:,1,None]
        valid=(dot>65)&(dot>.9*np.hypot(x,y))
        a=valid*dot*(1.-.035*np.abs(offsets))
        peak=np.argmax(a,axis=1)
        w=(np.abs(np.arange(len(offsets))-peak[:,None])<=2)*np.maximum(dot,0)
        dist=(w@offsets)/np.maximum(w.sum(1),1e-10)
        keep=(a.max(1)>0)&(abs(dist)<(4.6,3.5,2.5,2.)[i])
        if keep.sum()<22:return None
        step=np.linalg.lstsq(np.c_[rays[keep],np.ones(keep.sum())],dist[keep],rcond=None)[0]
        measured=fitted[:2]+rays[keep]*(fitted[2]+dist[keep,None])
        fitted+=step
        if abs(fitted[2]-radius)>5 or np.linalg.norm(fitted[:2]-pixel)>7:return None
    # Remove protruding finger edges by fitting a robust radial model.
    # Retain only well-distributed current gradients, then re-fit the sphere
    # from the measured points (never use the predicted circle as data).
    if len(measured)<40:return None
    for _ in range(4):
        delta=measured-fitted[:2]
        length=np.linalg.norm(delta,axis=1)
        error=length-fitted[2]
        weight=1./np.hypot(1.,error/.45)
        jac=np.c_[delta/np.maximum(length[:,None],1e-9),np.ones(len(length))]
        fitted+=np.linalg.lstsq(jac*weight[:,None],error*weight,rcond=None)[0]
    if abs(fitted[2]-radius)>5 or np.linalg.norm(fitted[:2]-pixel)>7:return None
    good=abs(np.linalg.norm(measured-fitted[:2],axis=1)-fitted[2])<=.95
    if good.mean()<.72:return None
    measured=measured[good]
    keep[keep]=good
    spread=float(np.linalg.eigvalsh(np.cov(rays[keep].T))[0])
    if keep.sum()<40 or spread<.095:return None
    return dict(boundary=measured.astype(np.float32).reshape(-1,1,2),
                pixel=fitted.tolist(),coverage=float(keep.mean()),direction_variance=spread)


_ARC_TRIPLES = np.array(list(combinations(range(22), 3))).T


def contrast_arc(image, pixel, radius):
    """Find a dark, partly hidden sphere when a finger splits the rim.

    The fixed palm reference defines only a search region. Vote with triples
    of measured edges and independently resample the rim on the fitted axis.
    """
    if not np.isfinite(np.r_[pixel, radius]).all() or not 10 <= radius <= 45:
        return None
    margin = int(np.ceil(radius + 12))
    x, y = np.rint(pixel).astype(int)
    if min(x, y, image.shape[1] - x, image.shape[0] - y) < margin:
        return None
    roi = image[y-margin:y+margin, x-margin:x+margin]
    # Increase contrast between a cool grey surface and the warm background.
    gray = cv2.cvtColor(roi, cv2.COLOR_RGB2GRAY)
    contrast = gray + 2 * (roi[:, :, 0].astype(np.int16) - roi[:, :, 2])
    field = cv2.GaussianBlur(np.uint8(np.clip(contrast, 0, 255)), (3, 3), .6).astype(np.float32)
    gradients = [cv2.Sobel(field, cv2.CV_32F, u, 1-u) for u in (1, 0)]
    angles = np.arange(180) * np.pi / 90
    rays = np.c_[np.cos(angles), np.sin(angles)]

    def sample(center, r, offsets):
        points = center + rays[:, None, :] * (r + offsets[None, :, None])
        uv = (points - [x-margin, y-margin]).astype(np.float32)
        gx, gy = [cv2.remap(g, uv, None, cv2.INTER_LINEAR) for g in gradients]
        dot = gx*rays[:, 0, None] + gy*rays[:, 1, None]
        return points, uv, dot, np.hypot(gx, gy)

    offsets = np.linspace(-10, 10, 41)
    points, uv, dot, magnitude = sample(pixel, radius, offsets)
    levels = cv2.remap(field, uv, None, cv2.INTER_LINEAR)
    keep = (dot > .82*magnitude) & (dot > 48)
    keep[:, 4:-4] &= (levels[:, :-8] < 141) & (levels[:, 8:] > 149)
    keep[:, :4] = keep[:, -4:] = False
    score = keep*dot / (1 + np.abs(offsets)/5.)
    pts = points[np.arange(len(rays)), score.argmax(axis=1)][score.max(axis=1) > 0]
    if len(pts) < 45:
        return None

    # Short arcs on a finger can support several incompatible circles.
    # Discard nearly collinear triples and reject competing strong fits.
    subset = pts[np.linspace(0, len(pts)-1, 22).round().astype(int)]
    a, b, c = subset[_ARC_TRIPLES]
    d, e = b-a, c-a
    cross = d[:, 0]*e[:, 1] - d[:, 1]*e[:, 0]
    valid = np.abs(cross) > .24*radius**2
    d, e, a, cross = d[valid], e[valid], a[valid], cross[valid]
    v, w = (d*d).sum(1)/2, (e*e).sum(1)/2
    centers = a + np.c_[v*e[:, 1]-w*d[:, 1], w*d[:, 0]-v*e[:, 0]] / cross[:, None]
    radii = np.linalg.norm(centers-a, axis=1)
    plausible = (np.linalg.norm(centers-pixel, axis=1) <= 7) & (abs(radii-radius) <= 2.)
    if not plausible.any():
        return None
    centers, radii = centers[plausible], radii[plausible]
    distances = np.hypot(centers[:, 0, None]-pts[:, 0], centers[:, 1, None]-pts[:, 1])
    votes = np.maximum(0., 1.-((distances-radii[:, None])/1.3)**2).sum(1)
    best = votes.argmax()
    center, r = centers[best].copy(), radii[best]
    alternate = (np.linalg.norm(centers-center, axis=1) > 4.) | (abs(radii-r) > 1.8)
    if np.any(votes[alternate] > .96*votes[best]):
        return None
    for threshold in (1.4, 1.15, .98):
        vector = pts-center
        distance = np.linalg.norm(vector, axis=1)
        mask = np.abs(distance-r) < threshold
        if mask.sum() < 40:
            return None
        matrix = np.c_[vector[mask]/distance[mask, None], np.ones(mask.sum())]
        step = np.linalg.lstsq(matrix, distance[mask]-r, rcond=None)[0]
        center += step[:2]
        r += step[2]
    if np.linalg.norm(center-pixel) > 7. or abs(r-radius) > 2.:
        return None
    measured = pts[np.abs(np.linalg.norm(pts-center, axis=1)-r) < .98]
    if len(measured) < 44 or np.linalg.eigvalsh(np.cov(((measured-center)/r).T))[0] < .095:
        return None

    # Only fresh subpixel peaks enter the downstream fisheye tangent cone.
    offsets = np.linspace(-2, 2, 17)
    _, _, dot, magnitude = sample(center, r, offsets)
    keep = (dot > .9*magnitude) & (dot > 65)
    score = keep*dot / (1 + .04*np.abs(offsets))
    peak = score.argmax(axis=1)
    weights = (np.abs(np.arange(len(offsets))-peak[:, None]) <= 3) * np.maximum(0, dot)
    shift = (weights @ offsets) / np.maximum(1., weights.sum(1))
    valid = (score.max(axis=1) > 0) & (abs(shift) < .95)
    if valid.sum() < len(rays)/3:
        return None
    spread = float(np.linalg.eigvalsh(np.cov(rays[valid].T))[0])
    if spread < .095:
        return None
    measured = center + rays[valid]*(r+shift[valid, None])
    return dict(boundary=measured.astype(np.float32).reshape(-1, 1, 2),
                pixel=np.r_[center, r].tolist(), coverage=float(valid.mean()),
                direction_variance=spread, method='contrast_arc')


def continuation_prior(witness,tick,palm,layout,grasp,measured,last):
    """Finger deflection corroborates a visual track, never establishes one."""
    if (witness.reference_local is None or witness.last_observed_tick is None or
            not 0<tick-witness.last_observed_tick<=10):
        return None
    residual=np.asarray(last)-np.asarray(measured)
    deflections=[]
    for finger in grasp.get('fingers',()):
        indices=[i for i,name in enumerate(layout.names) if name.startswith(f'right_finger{finger}_')]
        deflections.append(float(np.linalg.norm(residual[indices])))
    if not np.isfinite(deflections).all() or sum(x>.003 for x in deflections)<2:return None
    center=palm[:3,:3]@witness.reference_local+palm[:3,3]
    if not np.isfinite(center).all():return None
    # Move the search window, but keep the original reference and all
    # acceptance checks fixed so successive shifts cannot authorize drift.
    search=center
    if witness.history and tick==witness.history[-1][0]+1:
        search=palm[:3,:3]@witness.history[-1][3]+palm[:3,3]
    return dict(center=center,search=search,deflections_rad=deflections)


def observe(obs,robot,geometry,names,prior,anchor,support_z,radius=.021,supported=False,continuation=None):
    if anchor is None or support_z is None:return [],dict(reason='missing_current_search_prior_or_support')
    camera=prior['camera'];image=obs.rgb['cam_wrist_right'];K=np.array(camera['fisheye_camera_matrix']);D=np.array(camera['fisheye_distortion_coefficients']);gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);edges=cv2.Canny(gray,40,110);contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);extra=neutral_contours(image);edge_reports=dict(source='stable_gray_regions',count=len(extra));contours=list(contours)+extra;named=dict(zip(names,map(float,obs.q)));parent=robot.pose(named,camera['parent_link']);mount=np.eye(4);mount[:3,:3]=Rotation.from_euler('xyz',camera['offset_rpy']).as_matrix();mount[:3,3]=camera['offset_xyz'];T=parent@mount;poses=geometry.poses(named);hypotheses=[];checks=[]
    if supported:
        texture=texture_circles(image,with_boundary=True)
        contours.extend(np.asarray(d['boundary_pixels'],np.int32).reshape(-1,1,2) for d in texture)
        edge_reports['measured_texture_rims']=len(texture)
    candidates=[(contour,None) for contour in contours]
    if not supported:
        local=T[:3,:3].T@(np.asarray(anchor)-T[:3,3]);distance=float(np.linalg.norm(local))
        if local[2]>.03 and .07<distance<1.2:
            pixel=cv2.fisheye.projectPoints(local.reshape(1,1,3),np.zeros(3),np.zeros(3),K,D)[0].reshape(2)
            expected_radius=radius/distance*K[0,0]
            if np.isfinite(pixel).all() and 10<=expected_radius<=45:
                rims=partial_rims(image,pixel,expected_radius)
                candidates.extend((rim['boundary'],{key:value for key,value in rim.items() if key!='boundary'}) for rim in rims)
                edge_reports['measured_partial_rims']=len(rims)
    # Try the corroborated current rim only if the ordinary observer
    # found no valid sphere. Never break a tie or override observed loss.
    if continuation is not None and not supported:
        candidates.extend((None,(scale,warm)) for warm in (False,True) for scale in (.7,1.1,.45))
        candidates.append((None,'contrast_arc'))
    for contour,partial in candidates:
        tracking=contour is None
        if tracking:
            if hypotheses:break
            prior_center=continuation['center']
            contrast=partial=='contrast_arc'
            seed=prior_center if contrast else continuation.get('search',prior_center)
            local=T[:3,:3].T@(seed-T[:3,3])
            distance=float(np.linalg.norm(local))
            if local[2]<=.03 or not .07<distance<1.2:break
            pixel=cv2.fisheye.projectPoints(local.reshape(1,1,3),np.zeros(3),np.zeros(3),K,D)[0].reshape(2)
            expected=radius/distance*K[0,0]
            if not np.isfinite(pixel).all() or not 10<=expected<=45:break
            if contrast:
                partial=contrast_arc(image,pixel,expected)
            else:
                scale,warm=partial
                partial=continuation_rim(image,pixel,expected,scale,warm)
                if partial is not None:partial.update(sigma_px=scale,warm_contrast=warm)
            if partial is None:continue
            contour=partial.pop('boundary')
            partial['deflections_rad']=continuation['deflections_rad']
        if len(contour)<12:continue
        area=cv2.contourArea(contour)
        if not 25<area<7000:continue
        x,y,w,h=cv2.boundingRect(contour)
        if min(w,h)<5 or max(w,h)/min(w,h)>2.5 or x<3 or y<3 or x+w>=637 or y+h>=477:continue
        if area/(w*h)<.45:continue
        mask=np.zeros(image.shape[:2],np.uint8);cv2.drawContours(mask,[np.rint(contour).astype(np.int32)],-1,255,-1);values=hsv[mask>0]
        if np.median(values[:,1])>105 or np.median(values[:,2])<90:continue
        fit=sphere_from_contour(contour,K,D,radius)
        if fit is None or fit['angular_residual_rad']>.010 or not .07<fit['range_m']<1.2:continue
        C=T[:3,:3]@fit['center_camera_m']+T[:3,3];support_error=abs(float(C[2]-support_z-radius))
        if tracking and (fit['angular_residual_rad']>.006 or np.linalg.norm(C-prior_center)>.008):continue
        if supported:
            (u,v),(a,b),angle=cv2.fitEllipse(contour)
            if min(a,b)/max(a,b)<.70 or not .65<area/(np.pi*a*b/4)<1.3:continue
            xy=cv2.fisheye.undistortPoints(np.array([[[u,v]]],float),K,D).reshape(2);axis=np.r_[xy,1.];axis/=np.linalg.norm(axis);ray=T[:3,:3]@axis
            if ray[2]>=-.15:continue
            distance=(support_z+radius-T[2,3])/ray[2]
            if not .07<distance<1.2:continue
            xy=cv2.fisheye.undistortPoints(np.asarray(contour,float),K,D).reshape(-1,2);rays=np.c_[xy,np.ones(len(xy))];rays/=np.linalg.norm(rays,axis=1)[:,None];angles=np.arccos(np.clip(rays@axis,-1,1));angular=float(np.median(angles));size=distance*np.sin(angular)
            if abs(size-radius)>max(.003,1.5*distance/K[0,0]):continue
            C=T[:3,3]+distance*ray;support_error=0.
        prior_distance=float(np.linalg.norm(C[:2]-np.asarray(anchor)[:2]));accepted=support_error<=.025 and prior_distance<=.15
        report=dict(pixel_bounds=[x,y,w,h],support_error_m=support_error,anchor_distance_m=prior_distance,angular_residual_rad=fit['angular_residual_rad'],accepted=bool(accepted));checks.append(report)
        if partial is not None:report['partial_rim']=partial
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
        hypotheses.append(dict(center=C.tolist(),radius=radius,source='current_wrist_bearing_supported_sphere' if supported else 'nominal_wrist_fisheye_sphere',support_error_m=support_error,angular_residual_rad=fit['angular_residual_rad'],range_m=fit['range_m'],mount_uncertainty_m=float(mount_uncertainty),silhouette_range_uncertainty_m=range_error,uncertainty_m=range_error+float(mount_uncertainty),robot_gap_m=gap,pixel_bounds=[x,y,w,h],score=fit['angular_residual_rad']))
        if partial is not None:hypotheses[-1].update(source='current_partial_wrist_silhouette',partial_rim=partial,score=-partial['coverage']+fit['angular_residual_rad'])
        if tracking:hypotheses[-1]['source']='current_corroborated_rim'
    hypotheses.sort(key=lambda r:('partial_rim' in r,r['score']));unique=[]
    for r in hypotheses:
        if not any(np.linalg.norm(np.array(r['center'])-x['center'])<.012 for x in unique):unique.append(r)
    return unique,dict(continuation_accepted=len(unique)==1 and unique[0]['source']=='current_corroborated_rim',
                       reason='unique_current_wrist_sphere' if len(unique)==1 else 'ambiguous_or_unobserved',checks=checks,edge_proposals=edge_reports,scope='known sphere radius and nominal camera mount; 5mm/axis and1deg/axis randomization unobserved, no actual extrinsics or object truth')
