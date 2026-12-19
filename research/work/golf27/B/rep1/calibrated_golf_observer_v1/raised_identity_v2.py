"""Independent support/cap tests reject planar textures before identity admission.

This is an offline prototype. A successful geometric fit does not certify an
online grasp domain. No truth, run identifier or task score enters this class.
"""
import numpy as np
from plane_homography_v3 import Observer as Parent
from registration_transform import effective_translation
from stereo_surface import ORIGIN
from vision import BASE_R,BASE_T

class Observer(Parent):
    def observe(self,obs,geometry,names,tick,radius=.021):
        candidates,report=super().observe(obs,geometry,names,tick,radius)
        if report.get('domain')!='hypotheses_only':return [],report
        world,valid,height,hsv,plane=self.surface.last_surface
        cal=report['calibration'];R=np.array(cal['pooled']['rotation']);T=effective_translation(cal['pooled'],ORIGIN)
        world=world@R.T+T;support=cal['plane_corrected'][2];height=world[:,:,2]-support
        accepted=[];checks=[];yy,xx=np.indices(height.shape)
        for candidate in candidates:
            u,v,r=candidate['pixels'][1];rho=np.hypot(xx-u,yy-v)/r
            core=(rho<=.6)&valid;annulus=(rho>=1.4)&(rho<=2.)&valid
            item=dict(pixel=candidate['pixels'][1],core_pixels=int(core.sum()),ring_pixels=int(annulus.sum()))
            if core.sum()<6 or annulus.sum()<8:
                checks.append(dict(item,accepted=False,reason='insufficient_stereo_cap_or_support'));continue
            cap=float(np.median(height[core]));ring=float(np.median(height[annulus]))
            C=BASE_R@np.asarray(candidate['center'])+BASE_T
            residual=float(np.median(abs(np.linalg.norm(world[core]-C,axis=1)-radius)))
            delta=cap-ring
            reasons=[]
            if not .010<=delta<=.060:reasons.append('no_raised_cap_over_local_ring')
            if abs(ring)>.012:reasons.append('ring_not_on_support')
            if residual>.012:reasons.append('sphere_surface_mismatch')
            item.update(cap_height_m=cap,ring_height_m=ring,cap_above_ring_m=delta,sphere_residual_m=residual,accepted=not reasons,reason='supported_raised_sphere' if not reasons else ';'.join(reasons));checks.append(item)
            if reasons:continue
            uncertainty=float(candidate['uncertainty_m'])+float(cal['uncertainty_m'])+residual
            accepted.append(dict(candidate,cap_check=item,uncertainty_m=uncertainty))
        # Ambiguity and large uncertainty are explicit domain failures, not best-score picks.
        status='unique_supported_hypothesis' if len(accepted)==1 else 'ambiguous_supported_hypotheses' if accepted else 'no_supported_sphere'
        return accepted,dict(report,domain=status,cap_checks=checks,scope='not an admitted capture controller; metric calibration uncertainty retained; temporal identity and hand-relative capture still required')
