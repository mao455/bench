"""Legal final finger-setpoint domain; no object or simulator truth.
A command at a hard stop does not imply the physical joint remains inside it.
"""
import numpy as np

def interior_proposal(names,groups,lower,upper,measured,last,nominal,previous_q=None):
 target=np.asarray(nominal,dtype=float).copy();rows=[]
 for side in ('right','left'):
  for name in groups[side+'_hand']:
   i=names.index(name);width=float(upper[i]-lower[i]);margin=min(.05,.05*width)
   lo=float(lower[i]+margin);hi=float(upper[i]-margin)
   # Range inset is fixed before the trial, based on finite motor tracking
   # reserve. It is an engineering screen, not a certified dynamics bound.
   bounded=float(np.clip(target[i],lo,hi));target[i]=float(last[i]+np.clip(bounded-last[i],-.08,.08))
   q=float(measured[i]);dq=0. if previous_q is None else q-float(previous_q[i]);forecast=q+dq
   if abs(target[i]-nominal[i])>1e-8 or q<lo or q>hi:
    rows.append(dict(joint=name,measured_rad=q,nominal_rad=float(nominal[i]),issued_rad=float(target[i]),lower_margin_rad=q-float(lower[i]),upper_margin_rad=float(upper[i])-q,command_reserve_rad=margin,one_tick_constant_velocity_forecast_rad=forecast,forecast_inside=bool(lower[i]<=forecast<=upper[i])))
 return target,dict(decision='interior_finger_setpoint' if np.max(abs(target-nominal))>1e-7 else 'retain_parent',changed=bool(np.max(abs(target-nominal))>1e-7),joints=rows,physical_feasibility='unknown_under_external_contact',method_domain='finite_setpoint_reserve_inside_original_joint_range',observation_sufficient=True,uncertainty='constant-velocity diagnostic is not a contact model; 50mrad or5percent range inset is not a certified tracking bound',allowed_side_effects='finger changes <=0.08rad per tick; original arm target retained before final collision and support checks',estimated_ticks=1)
