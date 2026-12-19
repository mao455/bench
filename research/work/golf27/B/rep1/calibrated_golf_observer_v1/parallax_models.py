"""Compare a supported sphere with the explicit flat-texture alternative."""
import numpy as np
from camera_domain import assess
from vision import F,BASE_T,base
from stereo_surface import ORIGIN

def project(H,pixel):
    v=np.asarray(H)@np.r_[pixel[:2],1.];return v[:2]/v[2]

def compare(candidate,report,pixel_error=1.):
    z=report['calibration']['plane_corrected'][2]-BASE_T[2]
    camera=assess(report['top_plane_H'],z,F,base([0.,0.,1.8]))
    if not camera['available']:return dict(domain='unknown',reason='camera_domain_unavailable')
    A=np.array(camera['estimated_origin_m']);B=base(ORIGIN+np.array(report['calibration']['pooled']['translation_m']))
    a,b=candidate['pixels'];Ha=np.array(report['top_plane_H']);Hb=np.array(report['left_plane_H']);pa=project(Ha,a);pb=project(Hb,b)
    slopes=(pa-A[:2])/(A[2]-z)-(pb-B[:2])/(B[2]-z);difference=pa-pb;sensitivity=float(np.linalg.norm(slopes))
    if sensitivity<.03:return dict(domain='unknown',reason='insufficient_height_parallax')
    height=float(difference@slopes/(slopes@slopes));residual=float(np.linalg.norm(difference-height*slopes));radius=candidate['radius']
    ja=max(np.linalg.norm(project(Ha,np.array(a[:2])+d)-pa) for d in [[1,0],[0,1]])
    jb=max(np.linalg.norm(project(Hb,np.array(b[:2])+d)-pb) for d in [[1,0],[0,1]])
    # This engineering error band is exposed and perturbed, not a certified bound.
    sigma=float(np.sqrt(report['plane_fit_median_m']**2+(pixel_error*ja)**2+(pixel_error*jb)**2+.0005**2));band=2*sigma/sensitivity
    interval=[height-band,height+band];null_possible=interval[0]<=0<=interval[1];sphere_possible=interval[0]-.005<=radius<=interval[1]+.005
    domain='sphere_separated_from_flat' if sphere_possible and not null_possible and residual<=2*sigma else 'flat_or_height_ambiguous' if null_possible else 'supported_sphere_model_rejected'
    return dict(domain=domain,estimated_height_m=height,height_interval_m=interval,flat_gap_m=float(np.linalg.norm(difference)),sphere_gap_m=float(np.linalg.norm(difference-radius*slopes)),orthogonal_residual_m=residual,pixel_error_px=pixel_error,sigma_m=sigma,flat_possible=null_possible,sphere_possible=sphere_possible,reason='two_view_height_model_competition',scope='conditional on existing table correspondences and center-noise model; does not establish whole-object identity')
