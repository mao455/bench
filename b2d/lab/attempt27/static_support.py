"""A fixed tabletop model survives loss of fresh calibration observations.
Only the expiry decision changes; missing/conflicting models still abstain.
"""
from .contracts import support_domain as observed_domain

def support_domain(measured_clearance,issued_clearance,plane_age,plane_spread,remaining,margin=.03):
 result=observed_domain(measured_clearance,issued_clearance,plane_age,plane_spread,remaining,margin)
 fixed_valid=plane_age is not None and 0<=plane_age<1190 and plane_spread is not None and plane_spread<=.012
 stale=fixed_valid and plane_age>10
 if stale:
  risk=min(issued_clearance)<margin
  result.update(allow=not risk,observation_sufficient=True,method_domain='fixed_support_model',decision='raise_reference' if risk else 'retain_checked_parent')
 result.update(latest_observation_fresh=plane_age is not None and 0<=plane_age<=10,static_model_prediction=bool(stale),support_motion_prior='task tabletop fixed within one normal episode; reset clears model',uncertainty_scope='original initial registration/geometry uncertainty retained, not reduced by persistence; zero process motion for fixed table is a declared prior, not an8mm accuracy certificate',prediction_horizon='remaining current episode only; no prediction across reset',static_model_conflict=plane_spread is None or plane_spread>.012)
 return result
