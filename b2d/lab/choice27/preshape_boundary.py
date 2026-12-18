"""Pure preaction hand-model forecast. No images, files, scores or object state."""
import numpy as np

def cavity(geometry,names,q):
    poses=geometry.poses(dict(zip(names,map(float,q))))
    opposite=np.mean([poses[f'right_finger{k}_tip_link'][:3,3] for k in range(2,6)],axis=0)
    return .5*(poses['right_finger1_tip_link'][:3,3]+opposite)

def forecast(geometry,names,nominal_reference,folded_reference):
    a=np.asarray(nominal_reference,float);b=np.asarray(folded_reference,float)
    if a.shape!=(len(names),) or b.shape!=a.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Missing/nonfinite named forecast reference')
    drift=cavity(geometry,names,b)-cavity(geometry,names,a)
    magnitude=float(np.linalg.norm(drift)*1000)
    zone='C_favored' if magnitude>13.5 else 'no_compensation_advantage_predicted' if magnitude<7.5 else 'unknown'
    return dict(prediction_version='preshape-v2-recorded-inputs',nominal_cavity_drift_mm=(drift*1000).tolist(),drift_norm_mm=magnitude,
                threshold_mm=10.5,provisional_error_band_mm=3.,zone=zone,forecast_C_G=True if zone=='C_favored' else None,forecast_B_G=None)
