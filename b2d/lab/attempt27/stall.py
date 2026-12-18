"""Physical no-progress windows independent of controller phase, object labels or case IDs."""
import numpy as np
from .signals import blocks

def detect(q,centers,remaining_work,minimum_ticks=60):
 q=np.asarray(q);centers=np.asarray(centers);n=len(q)
 if n<minimum_ticks:return []
 quiet=np.zeros(n,dtype=bool)
 for t in range(minimum_ticks-1,n):
  a=t-minimum_ticks+1
  joint_span=float(np.max(np.ptp(q[a:t+1],axis=0)))
  object_span=float(np.max(np.linalg.norm(centers[a:t+1]-centers[a],axis=-1)))
  quiet[t]=bool(remaining_work[t] and joint_span<.03 and object_span<.008)
 return [dict(kind='stalled_with_remaining_work',first_tick=max(0,a-minimum_ticks+1),confirmation_tick=a,end=b,unused_ticks=1190-a,thresholds=dict(window_ticks=minimum_ticks,joint_span_rad=.03,object_motion_m=.008),earliest_decision='failed action exit or predecessor handoff; inspect issued-command ownership') for a,b in blocks(quiet,5)]

def ineffective_motion(q,centers,palms,remaining_mask,window=100):
 q=np.asarray(q);centers=np.asarray(centers);palms=np.asarray(palms);bad=np.zeros(len(q),bool)
 for t in range(window-1,len(q)):
  a=t-window+1;objects=np.flatnonzero(remaining_mask[t])
  if not len(objects) or np.any(remaining_mask[a:t+1]!=remaining_mask[t]):continue
  moved=np.max(np.linalg.norm(centers[a:t+1,objects]-centers[a,objects],axis=-1))
  if moved>=.008:continue
  d0=np.min(np.linalg.norm(palms[a,:,None,:]-centers[a,objects,:][None,:,:],axis=-1),axis=0);d1=np.min(np.linalg.norm(palms[t,:,None,:]-centers[t,objects,:][None,:,:],axis=-1),axis=0)
  bad[t]=np.max(d0-d1)<.02
 return [dict(kind='ineffective_motion',first_tick=max(0,a-window+1),confirmation_tick=a,end=b,unused_ticks=1190-a,lost_delivery=bool(np.any(remaining_mask[-1])),loss_attribution='association with incomplete final work, not a causal loss estimate',thresholds=dict(window_ticks=window,object_motion_m=.008,approach_progress_m=.02),earliest_decision='continue current controller despite no object effect and no approach progress') for a,b in blocks(bad,5)]
