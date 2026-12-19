"""Separate contact-proxy threshold, actual center translation, speed and sample error."""
from collections import Counter
import numpy as np
from b2d.lab.core import read,write,digest
from b2d.lab.reach27.geometry import Geometry
from b2d.lab.attempt27.signals import RADII,blocks
from .audit import SP,OLD,first

OFFSETS=np.r_[np.zeros((1,3)),np.eye(3)*.015,-np.eye(3)*.015]

def prepared(G,names,q):
    P=G.poses(dict(zip(names,map(float,q))));sides=[]
    for side in ['right','left']:
        links=[];points=[]
        for i,name in enumerate(G.names):
            if not name.startswith(side+'_finger'):continue
            T=P[name];links.append((T,G.bounds[i]));points.append(G.meshes[i][0]@T[:3,:3].T+T[:3,3])
        sides.append(dict(palm=P[side+'_palm_link'][:3,3],links=links,points=np.concatenate(points)))
    return sides

def geometry(sides,B,table,radius=.075):
    gaps=[];support=[];palms=[]
    for hand in sides:
        ds=[];palms.append(hand['palm'])
        for T,bounds in hand['links']:
            c=(B-T[:3,3])@T[:3,:3];ds.append(np.linalg.norm(c-np.clip(c,bounds[0],bounds[1]))-radius)
        gaps.append(min(ds));pts=hand['points'];rho=np.linalg.norm(pts[:,:2]-B[:2],axis=1);support.append(bool(np.any((rho<.09)&(pts[:,2]<B[2]-.01)&(pts[:,2]>table-.003))))
    return np.array(gaps),np.dot(palms[0]-B,palms[1]-B)<0,any(support)

def screen_cross(G):
    c=next(r for r in read(SP/'records.json') if r['card']=='C035');x=np.load(OLD/'signals'/f'{c["run"]}_{c["layout"]}.npz');m=read(OLD/'signals'/f'{c["run"]}_{c["layout"]}.json');rule=read(OLD/'cross_geometry_rule.json');table=m['sample']['spatial']['table_height']['height_offset_m'];rows=[]
    for hand in ['H1','Hk']:
        a,b=rule[hand];frames=[prepared(G,m['names'],q) for q in x['q'][a:b]]
        for ball in ['B1','Bk']:
            B=x['C'][rule[ball+'_tick'],2]
            for shift in OFFSETS:
                tests=[geometry(p,B+shift,table) for p in frames]
                for threshold in [0.,.015,.030]:
                    active=[max(g)<threshold and opposite and support for g,opposite,support in tests]
                    rows.append(dict(hand=hand,ball=ball,center_translation_m=shift.tolist(),gap_threshold_m=threshold,pass_=bool(blocks(active,5)),passing_windows=blocks(active,5)))
    write(SP/'C035_cross_geometry_center_translation.json',dict(rows=rows,original_rule=rule,geometry_radius_m=.075,offset_scope='actual B+delta in shared base coordinates; zero plus six15mm axes, not an exhaustive uncertainty envelope',threshold_scope='0/15/30mm gap threshold independently varied; the old uncertainty field changed only this threshold',dynamics_counterfactual=False))
    print('cross center perturbations',[(h,b,sum(r['pass_'] for r in rows if r['hand']==h and r['ball']==b and r['gap_threshold_m']==.015)) for h in ['H1','Hk'] for b in ['B1','Bk']],flush=True)


def main():
    rows=read(SP/'records.json');eligible=[r for r in rows if r['study']=='attempt27' and r.get('confirmations',[None,None])[1] is not None];success=[r for r in eligible if r['confirmations'][2] is not None][:4];failed=[r for r in eligible if r['confirmations'][2] is None][:4];selected=success+failed
    rule=dict(selection_success=[r['card'] for r in success],selection_failure=[r['card'] for r in failed],selection='card order within confirmed/not-confirmed soccer among all second-delivery trajectories, no timing-based choice',gap_thresholds_m=[0,.015,.03],actual_center_translations_m=OFFSETS.tolist(),ball_speed_thresholds_m_s=[.01,.02,.04],sample_uncertainty_ticks_each=1,minimum_gap_duration_ticks=1,closure_proxy='mean nonthumb proximal joint1 command exceeds window-start value by0.08rad; separately test0.04/0.12',known_C035=True,blind_scope='frozen before this study video review; historical outcomes known, not a globally unseen holdout')
    freeze=SP/'soccer_timing_rule.json'
    if freeze.exists():assert read(freeze)==rule
    else:write(freeze,rule)
    G=Geometry();screen_cross(G);out=[]
    for r in selected+[next(r for r in rows if r['card']=='C035')]:
        path=OLD/'signals'/f'{r["run"]}_{r["layout"]}.npz';x=np.load(path);m=read(path.with_suffix('.json'));C=x['C'][:,2];gap=x['gap'][:,2]-(RADII[2]-m['radii_m'][2]);n=len(C);begin=r['confirmations'][1];end=r['confirmations'][2] or n;table=m['sample']['spatial']['table_height']['height_offset_m'];names=m['names'];a=x['a'];speed=np.r_[0,np.linalg.norm(np.diff(C,axis=0),axis=1)*20]
        # Broad interaction windows are from measured proximity, independent of controller phases.
        near=np.min(gap,axis=1)<.08;near[:begin]=False;near[end:]=False
        spans=blocks(near);merged=[]
        for l,h in spans:
            if merged and l-merged[-1][1]<=10:merged[-1][1]=h
            else:merged.append([l,h])
        if r['card']=='C035':merged=[[540,587],[650,711]]
        cache={};result=[]
        for l,h in merged:
            if h-l<3:continue
            for t in range(l,h):
                if min(gap[t])<.08:cache[t]=prepared(G,names,x['q'][t])
            for shift in OFFSETS:
                pert=np.array([geometry(cache[t],C[t]+shift,table,radius=float(RADII[2]))[0] if t in cache else gap[t] for t in range(l,h)])
                for threshold in [0.,.015,.03]:
                    arrival=[first(pert[:,s]<=threshold) for s in range(2)];arrival=[None if t is None else l+t for t in arrival]
                    result.append(dict(window=[l,h],translation_m=shift.tolist(),gap_threshold_m=threshold,right_first=arrival[0],left_first=arrival[1],arrival_difference_ticks=None if None in arrival else abs(arrival[0]-arrival[1]),sample_difference_interval=None if None in arrival else [max(0,abs(arrival[0]-arrival[1])-2),abs(arrival[0]-arrival[1])+2]))
            motion=[]
            for threshold in [.01,.02,.04]:
                t=first(speed[l:h]>threshold);t=None if t is None else l+t;motion.append(dict(threshold_m_s=threshold,first_tick=t,already_moving_at_window_start=bool(speed[l]>threshold),direction_at_first=None if t is None or t==0 else (C[t]-C[t-1]).tolist()))
            closure=[]
            for side in ['right','left']:
                ids=[i for i,name in enumerate(names) if name.startswith(side+'_finger') and 'finger1_' not in name and name.endswith('_joint1')];u=a[:,ids].mean(1)
                for threshold in [.04,.08,.12]:
                    t=first(u[l:h]-u[l]>=threshold);closure.append(dict(side=side,command_delta_threshold_rad=threshold,first_tick=None if t is None else l+t))
            for v in result:
                if v['window']==[l,h]:v['ball_motion']=motion;v['proximal_closure_command']=closure
        out.append(dict(card=r['card'],layout=r['layout'],soccer_confirmed=r['confirmations'][2] is not None,windows=merged,tests=result,scope='AABB/sphere possible-contact proxy only; identity, forces, rolling and dynamics not inferred'))
        print('soccer',r['card'],'windows',merged,'baseline',[(v['window'],v['arrival_difference_ticks']) for v in result if v['translation_m']==[0.,0.,0.] and v['gap_threshold_m']==.015],flush=True)
    write(SP/'soccer_timing_comparison.json',dict(rule_digest=digest(rule),records=out,accept_six_tick_universal_boundary=False,causal_claim=False))

if __name__=='__main__':main()
