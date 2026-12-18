"""M-v1 on the first400 actual frames, requiring every participating hand."""
import numpy as np

def verdict(layout,commands,geometry):
    frames=geometry.get('frames',[])[:400]
    if any(row.get('intersections') for row in frames):return dict(M='fail',participating_hands=[],reason='measured nominal selfintersection')
    a=np.asarray(commands);names=layout['active_joint_names'];participants=[]
    if len(frames)!=400 or a.ndim!=2 or len(a)<400 or a.shape[1]!=len(names) or not np.isfinite(a[:400]).all():return dict(M='unknown',participating_hands=[],reason='incomplete measured prefix')
    for side in ('right','left'):
        ix=[names.index(n) for group in (side+'_arm',side+'_hand') for n in layout['groups'][group]]
        if np.max(abs(a[:400,ix]-a[0,ix]))>.03:participants.append(side)
    complete=bool(participants) and all(geometry.get('withdraw_ticks',{}).get(side) is not None for side in participants)
    return dict(M='pass' if complete else 'unknown',participating_hands=participants,withdraw_ticks=geometry.get('withdraw_ticks',{}),reason='all participating hands checked' if complete else 'participating withdrawal unverified')
