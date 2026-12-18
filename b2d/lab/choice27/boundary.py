"""Frozen prospective feature: named q/model only, no outcome/history access."""
import numpy as np
RADIUS=.021
ERROR_BAND_MM=15.

def boundary(robot,geometry,q,local):
    poses=geometry.poses(q);P=poses['right_palm_link'];anchor=P[:3,:3]@np.asarray(local)+P[:3,3]
    low=min(float((v@poses[n][:3,:3].T+poses[n][:3,3])[:,2].min()) for n,(v,_) in zip(geometry.names,geometry.meshes) if n.startswith('right_finger'))
    margin=1000*(RADIUS+low-anchor[2])
    region='positive' if margin>ERROR_BAND_MM else 'negative' if margin<-ERROR_BAND_MM else 'uncertain'
    return dict(feature='supported_capture_floor_margin',value_mm=margin,threshold_mm=0.,error_band_mm=ERROR_BAND_MM,region=region,model='rigid sphere at observed support, frozen cavity prior; only model feasibility, not contact truth',predicted_A_loaded_excursion=region=='negative',predicted_B_G='unknown' if region!='positive' else 'pass',inputs=['named_measured_q','URDF_collision_geometry','registered_sphere_radius_and_local_prior'])

