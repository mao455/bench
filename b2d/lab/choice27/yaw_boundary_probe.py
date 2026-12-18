"""Diagnose coarse yaw sampling using the unchanged40mm legal projection rule."""
import sys
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import brentq
from b2d.lab.core import LAB,read,write,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .warm_capture_cutoff import resources


def main(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    record=next(e for e in events(run,ep) if e['skill_event']=='choice27_away_prediction')
    v=record['predictor_inputs'];l=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=l.names;arm=l.groups['right_arm'];ai=[names.index(n) for n in arm]
    robot,routes,checked=resources(CANDIDATES/c['option']);P=np.asarray(v['palm_matrix']);local=np.asarray(v['local_midpoint_m']);center=np.asarray(v['sphere_m']);away=(center-np.asarray(v['box_m']))[:2];away/=np.linalg.norm(away)
    angles=[x['yaw_rad'] for x in record['candidates']]
    def projection(angle):return float(np.dot((-Rotation.from_euler('z',angle).as_matrix()@P[:3,:3]@local)[:2],away)*1000)
    bracket=next(((a,b) for a,b in zip([0]+angles,angles) if projection(a)<40<=projection(b)),None)
    if bracket is None:return dict(card=cid,status='no_bracket')
    a,b=bracket;root=brentq(lambda x:projection(x)-40.0001,min(a,b),max(a,b));trial=[root,root+np.sign(root)*np.deg2rad(5),b];out=[]
    for yaw in trial:
        R=Rotation.from_euler('z',yaw).as_matrix()@P[:3,:3];previous=np.asarray(v['folded']);stages=[];ticks=0
        for phase,goal in [('rotate',P[:3,3]),('align',center-R@local+[0,0,.07]),('descend',center-R@local)]:
            endpoint=routes.solve(dict(zip(names,map(float,previous))),arm,previous[ai],goal,R,l.lower[ai]+1e-5,l.upper[ai]-1e-5)
            stage=dict(phase=phase,endpoint_found=endpoint is not None);stages.append(stage)
            if endpoint is None:break
            target=np.asarray(v['folded']).copy();target[ai]=endpoint;valid,bad,n=checked(routes.geometry,names,previous,target)
            ticks+=int(np.ceil(np.max(abs(target[ai]-previous[ai]))/.04));stage.update(path_valid=bool(valid),blocking_pairs=bad,path_samples=n,target=target.tolist(),goal_m=np.asarray(goal).tolist())
            if not valid:break
            previous=target
        complete=len(stages)==3 and all(x.get('path_valid',False) for x in stages)
        out.append(dict(yaw_rad=float(yaw),projection_mm=projection(yaw),complete_nominal_path=complete,required_ticks=ticks+70,within_original_budget=ticks+70<=v['remaining_owned_ticks'],stages=stages))
    result=dict(card=cid,input_cutoff_tick=record['input_cutoff_tick'],original_reason=record['reason'],bracket_rad=[a,b],boundary_yaw_rad=float(root),cases=out,source_sha256=sha(run/'policy.log'),scope='Same recorded legal sphere/box/FK, original40mm projection, original bounds/M/path and remaining220tick budget. Tests sampling boundary, not smaller clearance. Does not establish identity, native box contact or physical success.')
    write(SP/f'{cid}_yaw_boundary_probe.json',result)
    print(cid,[{k:v for k,v in x.items() if k!='stages'} for x in out],flush=True)
    return result


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
