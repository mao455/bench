"""Recover current stereo hypotheses from logged detector pixels/calibration.

This cannot recover an unlogged cross-view selection among distinct hypotheses.
No object truth, later image, or JPEG re-detection is used.
"""
import numpy as np


def reconstruct(report,F,origin,rotation,base_R,base_T,radius=.021):
    cal=report.get('calibration')
    if cal is None:return []
    reg=cal['pooled'];R=np.array(reg['rotation']);t=np.array(reg['translation_m'])+origin-R@origin;O=R@origin+t;camera=R@rotation;support=cal['plane_corrected'][2];out=[]
    for check in report.get('cap_checks',[]):
        if not check.get('accepted'):continue
        u,v,r=check['pixel'];ray=camera@np.array([(u-320)/F,(v-240)/F,1.]);depth=(support+radius-O[2])/ray[2];W=O+depth*ray;C=base_R.T@(W-base_T);size=r*depth/F;score=check['sphere_residual_m']+abs(size-radius);out.append(dict(center=C.tolist(),score_m=float(score),pixel=check['pixel']))
    out.sort(key=lambda r:r['score_m']);unique=[]
    for item in out:
        if not any(np.linalg.norm(np.array(item['center'])-prior['center'])<.015 for prior in unique):unique.append(item)
    return unique
