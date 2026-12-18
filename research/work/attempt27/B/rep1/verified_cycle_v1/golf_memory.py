"""Expire or correct every sphere hypothesis; never lock a stale identity."""
import numpy as np
class SphereMemory:
    def __init__(self):self.tracks=[]
    def update(self,tick,candidates,anchor):
        nexttracks=[]
        for d in candidates:
            C=np.asarray(d['center']);near=[x for x in self.tracks if 0<tick-x['tick']<=20 and np.linalg.norm(C-np.asarray(x['center']))<.02]
            old=min(near,key=lambda x:np.linalg.norm(C-np.asarray(x['center']))) if near else None
            history=[] if old is None else old['history'][-4:];history=history+[C.tolist()]
            spread=float(np.max(np.linalg.norm(np.array(history)-np.median(history,axis=0),axis=1)))
            nexttracks.append(dict(d,tick=tick,history=history,spread_m=spread,consistent=len(history)>=3 and spread<=.015))
        self.tracks=nexttracks+[x for x in self.tracks if 0<=tick-x['tick']<=20 and all(np.linalg.norm(np.asarray(x['center'])-np.asarray(y['center']))>.02 for y in nexttracks)]
        return self.select(tick,anchor)
    def select(self,tick,anchor):
        matches=[x for x in self.tracks if x['consistent'] and 0<=tick-x['tick']<=20 and np.linalg.norm(np.asarray(x['center'])[:2]-np.asarray(anchor)[:2])<.15]
        if not matches:return None
        d=min(matches,key=lambda x:np.linalg.norm(np.asarray(x['center'])[:2]-np.asarray(anchor)[:2]))
        return dict(center=np.asarray(d['center']).copy(),pixel=d['pixel'],radius_m=d['radius_m'],spread_m=d['spread_m'],observed_tick=d['tick'],age_ticks=tick-d['tick'],source='legal RGB supported-sphere history, current identity may change; expires20ticks')
