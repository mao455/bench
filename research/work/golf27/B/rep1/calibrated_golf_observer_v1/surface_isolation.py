"""A whole small sphere needs surrounding support, not one low median ring."""
import numpy as np

def assess(height,valid,pixel,tolerance=.012):
    u,v,r=pixel;yy,xx=np.indices(height.shape);rho=np.hypot(xx-u,yy-v)/r;ring=(rho>=1.4)&(rho<=2.);observed=ring&valid
    if observed.sum()<16:return dict(available=False,reason='insufficient_observed_support_ring')
    supported=np.abs(height)<=tolerance;fraction=float(np.mean(supported[observed]));angles=np.mod(np.arctan2(yy-v,xx-u),2*np.pi);sectors=[]
    for i in range(8):
        mask=observed&(angles>=i*np.pi/4)&(angles<(i+1)*np.pi/4)
        sectors.append(None if mask.sum()<3 else float(np.median(np.abs(height[mask]))))
    passing=sum(v is not None and v<=tolerance for v in sectors);available=fraction>=.8 and passing>=6
    return dict(available=available,reason='isolated_supported_object' if available else 'neighbor_or_partial_object_not_isolated',support_fraction=fraction,sector_medians_m=sectors,passing_sectors=passing,tolerance_m=tolerance,required_fraction=.8,required_sectors=6,scope='precontact isolated-sphere approximation; adjacent objects and occlusion abstain')

def filter_candidates(candidates,report,surface):
    from registration_transform import effective_translation
    from stereo_surface import ORIGIN
    if not candidates:return candidates,report
    cal=report['calibration'];R=np.array(cal['pooled']['rotation']);T=effective_translation(cal['pooled'],ORIGIN)
    world,valid,_,_,_=surface;height=(world@R.T+T)[:,:,2]-cal['plane_corrected'][2];accepted=[];checks=[]
    for index,candidate in enumerate(candidates):
        result=assess(height,valid,candidate['pixels'][1]);checks.append(dict(source_index=index,**result))
        if result['available']:accepted.append(dict(candidate,isolation=result))
    domain='unique_supported_hypothesis' if len(accepted)==1 else 'ambiguous_supported_hypotheses' if accepted else 'no_supported_sphere'
    return accepted,dict(report,domain=domain,isolation_checks=checks)
