"""Nominal feedback-aware arm reference; no object truth or frame identity."""
import numpy as np

def checked(geometry,names,measured,target):
    count=max(3,int(np.ceil(np.max(abs(target-measured))/.02))+1)
    for u in np.linspace(0.,1.,count):
        bad=geometry.check(dict(zip(names,map(float,measured+u*(target-measured)))))['intersections']
        if bad:return False,bad,count
    return True,[],count

def arm_reference(layout,measured,last,nominal):
    # 0.08rad is two existing 0.04rad command increments (100ms at20Hz).
    # Preserve fingers so a possible grasp is not opened by the tracking rule.
    target=np.asarray(nominal,float).copy();indices=[layout.names.index(n) for group in ('right_arm','left_arm') for n in layout.groups[group]]
    desired=np.clip(target[indices],measured[indices]-.08,measured[indices]+.08)
    target[indices]=last[indices]+np.clip(desired-last[indices],-.04,.04)
    return target,indices

def select(layout,geometry,measured,last,nominal):
    measured=np.asarray(measured,float);last=np.asarray(last,float);nominal=np.asarray(nominal,float)
    if any(value.shape!=layout.lower.shape or not np.isfinite(value).all() for value in (measured,last,nominal)):
        return None,dict(selected=None,reason='invalid_joint_vector')
    if np.any(measured<layout.lower-1e-4) or np.any(measured>layout.upper+1e-4):
        return None,dict(selected=None,reason='measured_joint_limit')
    if np.any(nominal<layout.lower) or np.any(nominal>layout.upper):
        return None,dict(selected=None,reason='target_joint_limit')
    target,arms=arm_reference(layout,measured,last,nominal)
    valid,bad,count=checked(geometry,layout.names,measured,target)
    phases=corner_failures(geometry,layout.names,layout.groups,measured,target)
    valid=valid and not phases
    report=dict(arm_tracking_error_rad=float(np.max(abs(last[arms]-measured[arms]))),reference_limit_rad=.08,command_limit_rad=.04,proposal_changed=bool(np.max(abs(target-nominal))>1e-7),selected='measured_arm_reference' if valid else None,nominal_path_samples=count,nominal_pairs=bad,phase_failures=phases)
    if valid:return target,report
    # An old commanded pose is not a measured stop. Cancel arm target error
    # within the same slew bound, holding the existing grasp command.
    brake=last.copy();brake[arms]+=np.clip(measured[arms]-last[arms],-.04,.04)
    clear,pairs,n=checked(geometry,layout.names,measured,brake)
    report.update(brake_path_samples=n,brake_pairs=pairs,selected='checked_arm_brake' if clear else None)
    phases=corner_failures(geometry,layout.names,layout.groups,measured,brake)
    report['brake_phase_failures']=phases
    if clear and not phases:return brake,report
    return None,report


import itertools
GROUPS=("right_arm","right_hand","left_arm","left_hand")

def corner_failures(g,names,groups,q,target):
 indices=[[names.index(n) for n in groups[k]] for k in GROUPS];bad=[]
 for phase in itertools.product((0,1),repeat=4):
  if phase in ((0,0,0,0),(1,1,1,1)):continue
  trial=np.array(q,dtype=float,copy=True)
  for enabled,ids in zip(phase,indices):
   if enabled:trial[ids]=target[ids]
  found=g.check(dict(zip(names,map(float,trial))))['intersections']
  if found:bad.append(dict(phase=list(phase),pairs=found))
 return bad
