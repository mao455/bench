"""Bounded planar reference and preservation of the checked parent action."""
import numpy as np

def slew_offset(previous,desired):
    desired=np.asarray(desired,float).copy()
    desired*=min(1.,.04/max(np.linalg.norm(desired),1e-12))
    delta=desired-previous
    return np.asarray(previous)+delta*min(1.,.003/max(np.linalg.norm(delta),1e-12))

def preserve_parent_other_joints(layout,nominal,checked):
    if checked is None:return nominal.copy(),False
    arm={layout.names.index(n) for n in layout.groups['right_arm']}
    other=[i for i in range(len(layout.names)) if i not in arm]
    # Never restore fingers after a geometry check: that would invalidate it.
    # A brake that changes any parent finger/partner joint is rejected in full.
    if not np.array_equal(checked[other],nominal[other]):return nominal.copy(),False
    return checked.copy(),True
