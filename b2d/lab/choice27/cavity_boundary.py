"""Pre-action geometry forecast; its provisional band is not object-state certainty."""
import numpy as np

def forecast(robot,names,q,hand_goal,center):
 measured=dict(zip(names,map(float,q)));planned=measured.copy();planned.update(hand_goal)
 def tips(state):return np.array([robot.pose(state,f'right_finger{i}_tip_link')[:3,3] for i in [1,2]])
 a=tips(measured);b=tips(planned);axis=a[1]-a[0];axis/=max(np.linalg.norm(axis),1e-9);shift=b.mean(0)-a.mean(0);drift=float(np.linalg.norm(shift-axis*(shift@axis))*1000)
 zone='C_favored' if drift>13.5 else 'no_advantage_predicted' if drift<7.5 else 'unknown'
 return dict(feature='planned_closure_transverse_midpoint_drift',value_mm=drift,boundary_mm=10.5,provisional_delta_mm=3.,zone=zone,
             forecast_C_G=True if zone=='C_favored' else None,forecast_B_G=None,
             forecast_relative='C_only' if zone=='C_favored' else 'unknown',
             expected_effect='C holds midpoint near stored sphere; B follows fixed palm. Lift prediction is a falsifiable hypothesis, not grasp certification.',
             gap_before_mm=float(np.linalg.norm(a[1]-a[0])*1000),gap_after_mm=float(np.linalg.norm(b[1]-b[0])*1000),
             midpoint_before_m=a.mean(0).tolist(),midpoint_after_fixed_palm_m=b.mean(0).tolist(),
             observed_center_m=None if center is None else np.asarray(center).tolist(),
             uncertainty='3mm is a provisional hand-tracking-scale band; object observation uncertainty remains15mm and may defeat either method')
