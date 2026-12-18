"""Named arm ownership; validate the combined action, not separate proposals."""
import numpy as np
from tracking_guard import checked

def indices(layout,side):
 return [layout.names.index(n) for group in (side+'_arm',side+'_hand') for n in layout.groups[group]]

def merge(layout,skill,actor):
 target=np.asarray(skill).copy();ix=indices(layout,'right');target[ix]=np.asarray(actor)[ix];return target

def combine(layout,geometry,measured,last,skill,actor):
 target=merge(layout,skill,actor);valid,pairs,count=checked(geometry,layout.names,measured,target)
 if valid:return target,dict(selected='combined_checked',path_samples=count,pairs=[],halt=False)
 valid_fallback,fallback_pairs,n=checked(geometry,layout.names,measured,actor)
 if valid_fallback:return np.asarray(actor).copy(),dict(selected='left_choice_revoked_right_ACT_continues',path_samples=count,pairs=pairs,fallback_samples=n,halt=False)
 return np.asarray(last).copy(),dict(selected='no_checked_increment',path_samples=count,pairs=pairs,fallback_pairs=fallback_pairs,halt=True,retained_command_certified=False)
