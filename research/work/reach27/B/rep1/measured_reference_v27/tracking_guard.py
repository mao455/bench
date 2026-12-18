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
    target,arms=arm_reference(layout,measured,last,nominal)
    valid,bad,count=checked(geometry,layout.names,measured,target)
    report=dict(arm_tracking_error_rad=float(np.max(abs(last[arms]-measured[arms]))),reference_limit_rad=.08,command_limit_rad=.04,proposal_changed=bool(np.max(abs(target-nominal))>1e-7),selected='measured_arm_reference' if valid else None,nominal_path_samples=count,nominal_pairs=bad)
    if valid:return target,report
    # An old commanded pose is not a measured stop. Cancel arm target error
    # within the same slew bound, holding the existing grasp command.
    brake=last.copy();brake[arms]+=np.clip(measured[arms]-last[arms],-.04,.04)
    clear,pairs,n=checked(geometry,layout.names,measured,brake)
    report.update(brake_path_samples=n,brake_pairs=pairs,selected='checked_arm_brake' if clear else None)
    if clear:return brake,report
    return None,report
