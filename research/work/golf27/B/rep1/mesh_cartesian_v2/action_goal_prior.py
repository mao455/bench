"""A spatial search prior from the existing current ACT prediction, not future data."""
import numpy as np

def propose(robot,layout,chunk,model_names,cavity_local):
    names=layout.names;actions=np.asarray(chunk,float).reshape(-1,len(model_names))
    if not len(actions) or not np.isfinite(actions).all():return None,dict(domain='unknown',reason='missing_finite_current_prediction')
    actions=actions[:,[list(model_names).index(n) for n in names]];bounded=np.clip(actions,layout.lower,layout.upper);centers=[]
    for vector in bounded:
        T=robot.pose(dict(zip(names,vector)));centers.append(T[:3,:3]@np.asarray(cavity_local)+T[:3,3])
    centers=np.array(centers);index=int(np.argmin(centers[:,2]));prox=[names.index(f'right_finger{k}_joint1') for k in range(2,6)];closure=bounded[:,prox].mean(1)
    return centers[index],dict(domain='search_prior_only',predicted_index=index,prediction_horizon_ticks=len(actions),center_m=centers[index].tolist(),proximal_excursion_rad=float(np.ptp(closure)),bounded_predicted_values=int(np.count_nonzero(actions!=bounded)),reason='lowest_predicted_capture_cavity',scope='current-query prediction before temporal aggregation; no future observation or object truth; not a grasp or feasibility certificate')
