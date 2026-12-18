"""Time the original route helper at a recorded legal input, without simulation."""
import sys,time,signal
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,events
from b2d.control import JointLayout
from .state import SP,CANDIDATES


def main(cid,tick):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    candidate=CANDIDATES/c['option'];sys.path.insert(0,str(candidate))
    from robot import Robot
    import sphere_route
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    ev=events(run,ep);held=next(e for e in reversed(ev) if e['tick']<=tick and e['skill_event']=='tennis_trial_lift_observed')
    ob=next(e for e in ev if e['tick']==tick and e['skill_event']=='sphere_transport_observation')
    tr=next(e for e in lines(run/'audit/action_trace.jsonl') if e['episode']==ep and e['physics_step']==tick*3-1)
    q=np.array(tr['qpos_post_step']);last=np.array(tr['full_target']);local=np.array(held['local_center_m']);box=np.array(ob['box_m'])
    radius=read(candidate/'tennis_prior.json')['radius_m'];g=Geometry();robot=Robot(g.path);records=[]
    for name in ['least_squares','path_clear','drop_clear']:
        original=getattr(sphere_route,name)
        def wrapper(*args,_name=name,_original=original,**kwargs):
            begin=time.monotonic();result=_original(*args,**kwargs)
            row=dict(function=_name,wall_s=time.monotonic()-begin)
            if _name=='least_squares':row.update(nfev=result.nfev)
            else:row.update(passed=bool(result[0]),detail=result[1])
            records.append(row);print(row,flush=True);return result
        setattr(sphere_route,name,wrapper)
    def timeout(*args):raise TimeoutError('Independent60s probe cap')
    signal.signal(signal.SIGALRM,timeout);signal.alarm(60);start=time.monotonic()
    result=None;route=None;error=None
    try:route,result=sphere_route.plan(robot,g,layout,q,last,local,box,radius,1190-tick)
    except Exception as e:error=repr(e)
    finally:signal.alarm(0)
    serialized_route=None if route is None else {k:([q.tolist() for q in v] if k=='waypoints' else v.tolist()) for k,v in route.items()}
    out=dict(card=cid,tick=tick,route=serialized_route,wall_s=time.monotonic()-start,error=error,result=result,calls=records,inputs=dict(q_measured=q.tolist(),last_issued=last.tolist(),held_local=local.tolist(),box=box.tolist(),radius=radius,remaining_ticks=1190-tick),source_sha256=sha(candidate/'sphere_route.py'),scope='Original production route helper, measured q from preceding60Hz step, issued target and policy-recorded RGB-derived held/box estimates. No privileged object state and no physical rerun. Instrumentation does not alter solver or path decisions.')
    write(SP/f'{cid}_transport_cost_probe.json',out);print('SUMMARY',{k:v for k,v in out.items() if k not in ['inputs','calls','result','route']},flush=True)


if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
