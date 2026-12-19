"""Legal measured/command phase corners and bounded alternatives, shared by replay."""
import itertools
import numpy as np
GROUPS=('right_arm','right_hand','left_arm','left_hand')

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

def coupled_clear(g,names,q,target):
 n=max(3,int(np.ceil(np.max(abs(target-q))/.02))+1)
 for u in np.linspace(0,1,n):
  bad=g.check(dict(zip(names,map(float,q+u*(target-q)))))['intersections']
  if bad:return False
 return True

def select(layout,g,q,last,nominal,extra_check=None):
 q=np.asarray(q,float);last=np.asarray(last,float);nominal=np.asarray(nominal,float);names=list(layout.names)
 failures=corner_failures(g,names,layout.groups,q,nominal)
 report=dict(changed=False,arrived=bool(failures),original_phase_failures=failures,decision='retain_parent',physical_feasibility='unknown_without_continuous_dynamics',scope='14finite arm/hand phase corners; original coupled path retained; no continuous envelope guarantee',alternatives=[])
 if not failures:return nominal.copy(),report
 options=[('brake_right_arm',('right_arm',)),('brake_left_arm',('left_arm',)),('brake_both_arms',('right_arm','left_arm')),('brake_all_groups',GROUPS)]
 for label,groups in options:
  trial=nominal.copy()
  for group in groups:
   ids=[names.index(n) for n in layout.groups[group]];limit=.04 if group.endswith('_arm') else .06
   trial[ids]=last[ids]+np.clip(q[ids]-last[ids],-limit,limit)
  trial=np.clip(trial,np.asarray(layout.lower)+1e-5,np.asarray(layout.upper)-1e-5)
  hard=coupled_clear(g,names,q,trial);mixed=corner_failures(g,names,layout.groups,q,trial) if hard else [];extra=bool(extra_check(trial)) if hard and not mixed and extra_check is not None else hard and not mixed
  report['alternatives'].append(dict(method=label,original_path_clear=hard,mixed_phase_clear=hard and not mixed,support_preserved=extra))
  if hard and not mixed and extra:
   report.update(changed=bool(np.max(abs(trial-nominal))>1e-7),decision=label)
   return trial,report
 report['decision']='no_checked_alternative_retain_parent_without_certificate'
 return nominal.copy(),report
