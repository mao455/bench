"""Frozen four-cell geometric screen; never a dynamics counterfactual."""
import numpy as np
from b2d.lab.core import read,write
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,card_source,extract,blocks

def evaluate(H,B,table,G,names,uncertainty):
 sides=['right','left'];records=[]
 for q in H:
  P=G.poses(dict(zip(names,map(float,q))));gap=[];low=[];palms=[]
  for side in sides:
   d=[];points=[];palms.append(P[side+'_palm_link'][:3,3])
   for i,name in enumerate(G.names):
    if not name.startswith(side+'_finger'):continue
    T=P[name];c=(B-T[:3,3])@T[:3,:3];d.append(np.linalg.norm(c-np.clip(c,G.bounds[i,0],G.bounds[i,1]))-.075)
    if name.endswith('link'):
     v=G.meshes[i][0];points.append(v@T[:3,:3].T+T[:3,3])
   gap.append(min(d));pts=np.concatenate(points);rho=np.linalg.norm(pts[:,:2]-B[:2],axis=1);under=pts[(rho<.09)&(pts[:,2]<B[2]-.01)&(pts[:,2]>table-.003)]
   low.append(bool(len(under)))
  opposite=float(np.dot(palms[0]-B,palms[1]-B))<0
  encircled=max(gap)<.015+uncertainty and opposite
  records.append(dict(gap=gap,opposing=opposite,under_support=any(low),pass_=encircled and any(low)))
 spans=blocks([r['pass_'] for r in records],5)
 return dict(geometric_pass=bool(spans),passing_windows=spans,min_bilateral_max_gap_mm=float(min(max(r['gap']) for r in records)*1000),opposing_ticks=sum(r['opposing'] for r in records),support_ticks=sum(r['under_support'] for r in records),uncertainty_m=uncertainty)

def main():
 rule=read(SP/'cross_geometry_rule.json');c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);G=Geometry();table=m['sample']['spatial']['table_height']['height_offset_m'];rows=[]
 for hk in ['H1','Hk']:
  start,end=rule[hk];H=x['q'][start:end]
  for bk in ['B1','Bk']:
   B=x['C'][rule[bk+'_tick'],2]
   tests=[evaluate(H,B,table,G,m['names'],u) for u in [-.015,0.,.015]]
   rows.append(dict(hand=hk,ball=bk,hand_window=[start,end],ball_tick=rule[bk+'_tick'],tests=tests))
 actual=next(r for r in rows if r['hand']=='Hk' and r['ball']=='Bk');valid=actual['tests'][1]['geometric_pass']
 out=dict(rule=rule,rows=rows,criterion_explains_measured_success=valid,interpretation='screen invalid: reject criterion before causal claims' if not valid else 'geometric feasibility only; speed, rolling, ball motion and contact cannot be interchanged',dynamic_counterfactual=False)
 write(SP/'C035_cross_geometry.json',out)
 for r in rows:print(r['hand'],r['ball'],[(t['uncertainty_m'],t['geometric_pass'],round(t['min_bilateral_max_gap_mm'],1)) for t in r['tests']])
 print('criterion_explains_success',valid)
if __name__=='__main__':main()
