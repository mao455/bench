"""Retain uncertainty in robot separation and reject nonphysical camera maps."""
from raised_identity_v2 import Observer as Parent
from camera_domain import assess
from vision import F,BASE_T,base

def admit(candidates,report):
    if 'top_plane_H' not in report:return candidates,report
    camera=assess(report['top_plane_H'],report['calibration']['plane_corrected'][2]-BASE_T[2],F,base([0.,0.,1.8]))
    report=dict(report,camera_domain=camera)
    if not camera['available']:return [],dict(report,domain='unknown',reason='physical_camera_domain_not_met')
    accepted=[c for c in candidates if c['robot_gap_m']>c['uncertainty_m']+.012]
    rejected=[dict(pixel=c['pixels'][0],robot_gap_m=c['robot_gap_m'],uncertainty_m=c['uncertainty_m'],required_clearance_m=c['uncertainty_m']+.012) for c in candidates if c['robot_gap_m']<=c['uncertainty_m']+.012]
    domain='unique_supported_hypothesis' if len(accepted)==1 else 'ambiguous_supported_hypotheses' if accepted else 'no_supported_sphere'
    return accepted,dict(report,domain=domain,robot_uncertainty_rejections=rejected,scope='precontact observation hypothesis; temporal identity and capture admission still required')

class Observer(Parent):
    def observe(self,obs,geometry,names,tick,radius=.021):
        return admit(*super().observe(obs,geometry,names,tick,radius))
