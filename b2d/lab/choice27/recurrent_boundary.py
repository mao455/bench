"""Legal-history cycle eligibility and nominal shape effect, without object state."""
import numpy as np

def eligibility(inputs):
    closing=inputs['proximal_mean_rad']-inputs['released_minimum_rad']>=.15
    descending=bool(inputs['consecutive_history'] and inputs['previous_z_m']-inputs['palm_z_m']>.001 and inputs['earlier_z_m']-inputs['previous_z_m']>.001)
    drop=inputs['released_peak_z_m']-inputs['palm_z_m']
    return dict(eligible=bool(closing or (descending and drop>=.030)),closing=bool(closing),descending=descending,palm_drop_mm=float(drop*1000),closure_excursion_rad=float(inputs['proximal_mean_rad']-inputs['released_minimum_rad']),thresholds=dict(closure_excursion_rad=.15,palm_drop_mm=30.,consecutive_downward_step_mm=1.))

def lower_surfaces(geometry,names,vector):
    poses=geometry.poses(dict(zip(names,map(float,vector))));values=[]
    for finger in range(2,6):
        lows=[float((v@poses[name][:3,:3].T+poses[name][:3,3])[:,2].min()) for name,(v,_) in zip(geometry.names,geometry.meshes) if name.startswith(f'right_finger{finger}_')]
        values.append(min(lows))
    return np.asarray(values)

def shape_forecast(geometry,names,baseline,folded):
    a=lower_surfaces(geometry,names,baseline);b=lower_surfaces(geometry,names,folded);rise=float((b.min()-a.min())*1000)
    return dict(nominal_surface_rise_mm=rise,per_finger_surface_rise_mm=((b-a)*1000).tolist(),provisional_band_mm=3.,zone='lower_distal_loading_predicted' if rise>3 else 'adverse_surface_motion' if rise< -3 else 'unknown',forecast_B_G=None,scope='Nominal finger envelope, not measured table clearance or native contact.3mm band provisional; actual following and retention must be evaluated.')
