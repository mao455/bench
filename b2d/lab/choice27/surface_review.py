"""Audit fixed-palm, fixed-wrist and per-finger reference contrasts independently."""
from collections import Counter
import sys, time
import h5py, numpy as np
from b2d.lab.core import PROJECT, LAB, read, write, lines, append, sha
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP, family
from .physics_audit import audit
from .pairs import compare
from .residual_boundary import ResidualWatch
from .capture_batch_review import independent_result

def lows(g,names,q):
    poses=g.poses(dict(zip(names,map(float,q))));out=np.full(5,np.inf)
    for name,(vertices,_) in zip(g.names,g.meshes):
        if not name.startswith('right_finger'):continue
        finger=int(name.split('_')[1].removeprefix('finger'))-1;T=poses[name]
        out[finger]=min(out[finger],float((vertices@T[:3,:3].T+T[:3,3])[:,2].min()))
    return out

def review(selection):
    s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')}
    missing=[cid for cid in s['order'] if cid not in results]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{selection}.json'
    if dest.exists():return read(dest)
    g=Geometry();rows=[]
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
        ev=events(run,ep);pred=lines(run/'audit/choice27_residual_predictions.jsonl')
        warning=next((r for r in pred if r['eligible']),None)
        trigger=next((r for r in ev if r['skill_event']=='choice27_residual_brake_trigger'),None)
        commands=[r for r in ev if r['skill_event']=='choice27_residual_brake_command']
        release=next((r for r in ev if r['skill_event']=='choice27_residual_brake_release'),None)
        forecast=next((r for r in ev if r['skill_event']=='choice27_surface_forecast'),None)
        layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        watch=ResidualWatch();mismatches=[]
        for expected in pred:
            t=expected['input_cutoff_tick'];P=g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'];A=g.poses(dict(zip(names,map(float,a[t-1]))))['right_palm_link']
            got=watch.update(t,names,q[t],a[t-1],P[:3,3],A[:3,3])
            for key in ['eligible','joint','tracking_error_rad','error_growth_rad','issued_hand_step_rad','palm_tracking_gap_mm']:
                x,y=got[key],expected[key]
                equal=x==y if x is None or y is None or isinstance(x,(bool,str)) else abs(x-y)<1e-5
                if not equal:mismatches.append(dict(tick=t,field=key))
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():audit(run,ep)
        phys=read(pp);status=read(run/'status.json');window=None
        if trigger is not None:
            t=trigger['input_cutoff_tick'];stop=min(t+25,len(q)-1);idx=list(range(t,stop+1))
            measured=np.array([lows(g,names,q[k]) for k in idx]);commanded=np.array([lows(g,names,a[k]) for k in idx]);reference=measured[0]+.010
            trace=[r for r in lines(run/'audit/action_trace.jsonl') if r['episode']==ep and 3*t<=r['physics_step']<3*(stop+1)]
            actual=np.array([r['qpos_post_step'] for r in trace]);ex=np.maximum(np.maximum(np.array(layout['lower'])-actual,actual-np.array(layout['upper'])),0)
            peaks={side:float(ex[:,[i for i,n in enumerate(names) if n.startswith(side+'_finger')]].max()) for side in ['right','left']}
            late=commanded[min(5,len(commanded)-1):]
            deficit=np.maximum(reference-late,0).max(0)*1000
            capture=independent_result(run,ep,t,stop+1)
            window=dict(start=t,end=stop,complete=stop==t+25,reference_finger_low_m=reference.tolist(),
                        max_after5tick_command_shortfall_mm=deficit.tolist(),
                        surface_prediction_met=bool(np.max(deficit)<=5) if stop==t+25 else None,
                        measured_final_displacement_mm=((measured[-1]-measured[0])*1000).tolist(),
                        commanded_final_displacement_mm=((commanded[-1]-commanded[0])*1000).tolist(),
                        per_hand_60Hz_peak_excess_rad=peaks,
                        held_G_in25ticks=capture['G_owned'],first_held_G_tick=capture['first_owned_G_tick'],
                        max_ball_lift_in25ticks_mm=capture['owned_max_lift_mm'],
                        measured_and_issued=[dict(tick=k,measured_low_m=measured[j].tolist(),issued_low_m=commanded[j].tolist()) for j,k in enumerate(idx)])
        rows.append(dict(results[cid],run_complete=status['state']=='executed',runtime_error=status.get('error'),
                         prediction_frames=len(pred),warning=warning,trigger=trigger,forecast=forecast,release=release,
                         changed_command_count=sum(r['accepted'] and r['command_difference_from_parent_rad']>1e-6 for r in commands),
                         first_command=commands[0] if commands else None,path_rejections=sum(not r['accepted'] for r in commands),
                         cancellations=sum(r['selection']=='cancel_pending_arm_tracking' for r in commands),
                         window=window,full_joint_peaks=phys['per_hand_peak_excess_rad'],
                         golf_max_lift_mm=phys['golf_max_lift_mm'],golf_first_sustained_lift_tick=phys['golf_first_sustained30mm_lift_tick'],
                         prediction_replay_mismatches=mismatches,G_final_delivered=results[cid]['retained_stages']>=2 if status['state']=='executed' else None))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid)
        fork=None if B['trigger'] is None else B['trigger']['input_cutoff_tick']
        prefix=compare(aid,bid,fork) if fork is not None else dict(same_history_prefix=None,causal_scope='unreached; prefix not evaluated')
        outcome='unknown' if A['G_final_delivered'] is None or B['G_final_delivered'] is None else 'B_only' if B['G_final_delivered'] and not A['G_final_delivered'] else 'A_only' if A['G_final_delivered'] and not B['G_final_delivered'] else 'both' if A['G_final_delivered'] else 'neither'
        pairs.append(dict(A=aid,B=bid,layout=A['episode'],prefix=prefix,outcome=outcome,retained_difference=B['retained_stages']-A['retained_stages']))
    groups={}
    for version in sorted({r['version'] for r in rows}):
        rr=[r for r in rows if r['version']==version];arrived=[r for r in rr if r['trigger'] is not None]
        groups[version]=dict(assigned=len(rr),layouts=len({r['episode'] for r in rr}),predictor_arrived=sum(r['prediction_frames']>0 for r in rr),
                            warnings=sum(r['warning'] is not None for r in rr),triggered=len(arrived),changed=sum(r['changed_command_count']>0 for r in rr),
                            surface_hits=sum(r['window']['surface_prediction_met'] is True for r in arrived),surface_false_positive=sum(r['window']['surface_prediction_met'] is False for r in arrived),
                            near_held_G=sum(r['window']['held_G_in25ticks'] for r in arrived),final_golf_delivered=sum(r['G_final_delivered'] is True for r in rr),
                            native_strict=sum(r['native'] is True and r['strict'] is True for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),
                            G_success_abstentions=len(rr),not_reached=len(rr)-len(arrived))
    children=[r for r in rows if r['role']=='intervention']
    recommendation='audit_grasp_handoff_and_repeat_best_against_original_parent' if any(r['G_final_delivered'] for r in children) else 'suspend_unload_only_repairs_and_change_precontact_geometry_or_identity' if any(r['trigger'] for r in children) else 'backtrack_to_firstball_and_ownership_arrival'
    out=dict(selection=selection,complete=True,assigned=len(rows),layouts=len({r['episode'] for r in rows}),rows=rows,pairs=pairs,groups=groups,new_next=recommendation,time=time.time())
    write(dest,out)
    for option in s['options']:
        if option['role']!='intervention':continue
        z=groups[option['name']]
        append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,arrivals=z['triggered'],effective=z['changed']>0,first_failure=recommendation,new_discrimination=z['triggered']>0,handoff_progress=z['final_golf_delivered']>0,evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=recommendation,evidence_sha256=sha(dest),time=time.time()))
    return out

if __name__=='__main__':
    import json
    result=review(sys.argv[1]);print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False,indent=2))
