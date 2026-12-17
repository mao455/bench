"""Finite continuous arm progress choices; no runtime object truth or episode identity."""
import numpy as np

def checked_path(geometry,names,measured,target):
    # Includes actual start and endpoints; sampled interpolation is only a nominal estimate.
    count=max(3,int(np.ceil(np.max(abs(target-measured))/.02))+1)
    for u in np.linspace(0.,1.,count):
        result=geometry.check(dict(zip(names,map(float,measured+u*(target-measured)))))
        if result['intersections']:return False,result['intersections'],int(count)
    return True,[],int(count)

def project(layout,geometry,measured,last,nominal):
    valid,pairs,count=checked_path(geometry,layout.names,measured,nominal)
    rows=[dict(choice='synchronous',valid=valid,pairs=pairs,path_samples=count)]
    if valid:return nominal.copy(),dict(selected='synchronous',alternatives=rows,changed=False)
    ri=[layout.names.index(n) for n in layout.groups['right_arm']]
    li=[layout.names.index(n) for n in layout.groups['left_arm']]
    arms=ri+li;delta=nominal-last;den=float(delta[arms]@delta[arms]);choices=[]
    for right,left in ((1.,1.),(1.,0.),(0.,1.),(1.,.5),(.5,1.),(.5,0.),(0.,.5)):
        target=last.copy();target[ri]+=right*delta[ri];target[li]+=left*delta[li]
        # Fingers retain their previous issued grasp command, including any existing hold.
        progress=float((target-last)[arms]@delta[arms]/max(den,1e-12))
        if progress<=1e-4:continue
        valid,bad,n=checked_path(geometry,layout.names,measured,target)
        label=f'arms_{right:g}_{left:g}_hands_hold';rows.append(dict(choice=label,valid=valid,pairs=bad,path_samples=n,relative_arm_progress=progress))
        if valid:choices.append((progress,label,target))
    if not choices:return None,dict(selected=None,alternatives=rows,changed=False)
    _,label,target=max(choices,key=lambda x:x[0]);return target,dict(selected=label,alternatives=rows,changed=True)
