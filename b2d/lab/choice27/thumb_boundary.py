"""Preaction nominal thumb-shape effect; no object observations or outcome access."""
import numpy as np


def lowest(geometry,names,vector):
    poses=geometry.poses(dict(zip(names,map(float,vector))))
    points=[v@poses[name][:3,:3].T+poses[name][:3,3] for name,(v,_) in zip(geometry.names,geometry.meshes) if name.startswith('right_finger1_')]
    if not points:raise ValueError('No nominal thumb collision geometry')
    return float(np.concatenate(points)[:,2].min())


def references(names,raw):
    base=np.asarray(raw,float).copy()
    for k in range(2,6):
        for j,value in [(3,.6),(4,.5)]:base[names.index(f'right_finger{k}_joint{j}')]=value
    folded=base.copy()
    for j,value in [(3,.6),(4,.5)]:folded[names.index(f'right_finger1_joint{j}')]=value
    return base,folded


def forecast(geometry,names,baseline,folded):
    a=np.asarray(baseline,float);b=np.asarray(folded,float)
    if a.shape!=(len(names),) or b.shape!=a.shape or not np.isfinite([a,b]).all():raise ValueError('Invalid named preaction shape vectors')
    za=lowest(geometry,names,a);zb=lowest(geometry,names,b);delta=(zb-za)*1000
    direction='thumb_shape_lower_excursion_predicted' if delta>3 else 'no_thumb_shape_benefit_predicted' if delta< -3 else 'unknown'
    return dict(prediction_version='thumb-v1',baseline_thumb_low_mm=za*1000,folded_thumb_low_mm=zb*1000,nominal_thumb_surface_lift_mm=delta,provisional_band_mm=3.,zone=direction,forecast_thumb_lower_excess=True if delta>3 else False if delta< -3 else None,forecast_G=None,scope='Nominal upward surface motion predicts relative loading reduction only; no contact-force measurement or sphere-capture success claim.')
