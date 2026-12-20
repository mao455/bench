"""Original 20/60 Hz evidence and strict ordered delivery; audit side only."""
from pathlib import Path
import sys, json, hashlib
import h5py, numpy as np, yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.geometry import Robot, hand_bounds, clearances
from .joints import TOLERANCE_RAD, DIAGNOSTIC_RAD, window
from .signals import RADII, blocks
from .geometry import events
from .state import SP

def first(mask):
    a=np.flatnonzero(mask)
    return int(a[0]) if len(a) else None


def stable_starts(mask,width=10):
    return np.flatnonzero(np.convolve(np.asarray(mask,int),np.ones(width,int),'valid')==width).astype(int).tolist() if len(mask)>=width else []


def classify_joint_delivery(first_step,confirm_tick,known=True):
    if confirm_tick is None:return 'no_delivery_confirmation'
    if not known:return 'unknown'
    if first_step is None:return 'no_recorded_violation'
    return 'before_or_at_confirmation' if first_step<=3*confirm_tick-1 else 'after_confirmation'


def joint_event(ex,q,a,steps,queries,names,lo,hi,threshold,which):
    active=ex.max(1)>threshold
    if not active.any():return None
    i=int(np.flatnonzero(active)[0]) if which=='first' else int(np.unravel_index(np.argmax(ex),ex.shape)[0])
    j=int(ex[i].argmax());spans=blocks(ex[:,j]>threshold);span=next((p for p in spans if p[0]<=i<p[1]),None)
    return dict(physics_step=int(steps[i]),issued_policy_tick=int(queries[i]-1),next_observed_tick=int(steps[i]//3+1),joint=names[j],q_rad=float(q[i,j]),issued_rad=float(a[i,j]),lower_rad=float(lo[j]),upper_rad=float(hi[j]),excess_rad=float(ex[i,j]),command_excess_rad=float(max(lo[j]-a[i,j],a[i,j]-hi[j],0)),episode_duration_s=float((ex[:,j]>threshold).sum()/60),span_steps=None if span is None else [int(steps[span[0]]),int(steps[span[1]-1])+1],recovered_at_step=None if span is None or span[1]==len(steps) else int(steps[span[1]]),threshold_rad=threshold)


def conditions(h):
    up=PROJECT/'data/Bench2Dex';sys.path.insert(0,str(up))
    from success.condition_evaluator import evaluate_condition_tree
    cfg=yaml.safe_load((up/'scenes/27_ball_box_loading.yaml').read_text());inside=[];good=[];speed=[]
    for st in cfg['metrics']['stages']:
        c=st['success_condition'];z=next(v for v in c['conditions'] if v['type']=='object_in_container_zone');obj,box=z['object'],z['container'];op=h[f'objects/{obj}/pose_world'][:];bp=h[f'objects/{box}/pose_world'][:];vel=h[f'objects/{obj}/lin_vel_world'][:];ins=[];g=[]
        for p,b,v in zip(op,bp,vel):
            state={obj:dict(pose_world=p,lin_vel_world=v),box:dict(pose_world=b)}
            ins.append(bool(evaluate_condition_tree(z,state,{'dt':.05})));g.append(bool(evaluate_condition_tree(c,state,{'dt':.05})))
        inside.append(ins);good.append(g);speed.append(np.linalg.norm(vel,axis=1))
    return np.array(inside).T,np.array(good).T,np.array(speed).T


def physical_features(x,good,inside,events_,layout):
    n=len(good);C=x['C'];p=x['palm'][:,:,:3,3];gap=x['gap'];starts=[stable_starts(good[:,i]) for i in range(4)];firsts=[v[0] if v else None for v in starts];confirm=[None if v is None else v+9 for v in firsts];rows=[]
    for obj in range(4):
        begin=0 if obj==0 else confirm[obj-1]
        if begin is None:
            rows.append(dict(object=obj,status='predecessor_not_delivered',entry=None,confirmation=confirm[obj]));continue
        begin=int(begin);end=n if confirm[obj] is None else confirm[obj]+1
        entry=first((np.min(gap[:,obj,:],axis=1)<.08)&(np.arange(n)>=begin)&~inside[:,obj]);entry=None if entry is None else int(entry)
        held=[];slips=[];closures=[]
        for side,side_name in enumerate(['right','left']):
            rel=C[:,obj]-p[:,side];rel_change=np.r_[np.zeros(5),np.linalg.norm(rel[5:]-rel[:-5],axis=1)];hand_rise=np.r_[np.zeros(5),p[5:,side,2]-p[:-5,side,2]]
            lift=(C[:,obj,2]-C[0,obj,2]>.02)&(gap[:,obj,side]<.03)&(rel_change<.02)&(hand_rise>.01)&(np.arange(n)>=begin)&~inside[:,obj]
            spans=blocks(lift,3);held.extend(dict(side=side_name,start=a,end=b) for a,b in spans)
            for a,b in spans:
                later=min(n,b+20);d=np.linalg.norm(rel[b:later]-rel[b-1],axis=1);drop=C[b-1,obj,2]-C[b:later,obj,2]
                bad=first((d>.025)&(drop>.01)&~inside[b:later,obj])
                if bad is not None:slips.append(dict(side=side_name,tick=b+bad,relative_change_m=float(d[bad]),drop_m=float(drop[bad])))
            ids=[j for j,k in enumerate(layout['active_joint_names']) if k.startswith(side_name+'_finger') and k.endswith('_joint1') and 'finger1_' not in k]
            u=x['a'][:,ids].mean(1);delta=np.r_[np.zeros(3),u[3:]-u[:-3]];near=(gap[:,obj,side]<.08)&(np.arange(n)>=begin)&(np.arange(n)<end)
            k=first((delta>.03)&near)
            if k is not None:closures.append(dict(side=side_name,tick=k,proxy='mean nonthumb proximal joint1 command increases >0.03rad over3ticks while nominal gap<80mm'))
        release=first(good[:,obj]&(np.min(gap[:,obj,:],axis=1)>.04))
        rows.append(dict(object=obj,status='delivered' if confirm[obj] is not None else 'not_reached' if entry is None else 'attempted_no_delivery',entry=entry,confirmation=confirm[obj],stable_start=firsts[obj],release_with_nominal40mm_clearance=release,closure_command_proxies=closures,measured_carry_lift_spans=held,slip_candidates=slips,peak_dz_m=float((C[:,obj,2]-C[0,obj,2]).max()),geometric_exits=[a for a,b in blocks(~inside[:,obj]) if a>0],final_spatial_inside=bool(inside[-1,obj]),terminal_stable=bool(good[-10:,obj].all()) if n>=10 else None,never_lifted20mm=not bool(np.any(C[:,obj,2]-C[0,obj,2]>.02))))
    return rows,starts


def ordered_exposure(confirmations,n,ex,formal,initial,aligned,complete):
    rows=[]
    for i,c in enumerate(confirmations):
        prior=confirmations[:i]
        if any(v is None for v in prior) or any(a>=b for a,b in zip(prior,prior[1:])):
            rows.append(dict(stage=i,status='predecessor_not_delivered'));continue
        start=0 if i==0 else prior[-1];done=c is not None and c>=start;end=c if done else n-1;begin_step=3*start;end_step=min(0 if ex is None else len(ex),3*end)
        active=None if ex is None else ex[begin_step:end_step].max(1)>TOLERANCE_RAD
        legal=None if not aligned else bool(initial and (formal is None or formal['physics_step']>=begin_step))
        rows.append(dict(stage=i,start_tick=start,end_tick=end,delivered=done,exposure_s=max(0,end_step-begin_step)/60,entered_compliant=legal,new_first_violation=bool(formal is not None and begin_step<=formal['physics_step']<end_step),outside_seconds=None if active is None else float(active.sum()/60),anomaly_onsets=None if active is None else len(blocks(active)),status='censored' if not done and not complete else 'completed' if done else 'not_completed',native_early_stop=complete and n<1190))
    return rows


def audit_record(row):
    cid=row['card'];run=LAB/'runs'/row['run'];ep=row['layout'];dest=SP/'records'/f'{row["study"]}_{cid}.json';base=dict(card=cid,study=row['study'],run=row['run'],layout=ep,aliases=row['aliases'],score=row['score'],selection=row['registration'].get('selection'),version=row['registration'].get('option',row['score'].get('version')),role=row['registration'].get('role'))
    recordings=list((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
    if not recordings:
        out=dict(base,status='canceled_before_execution' if row['score'].get('canceled_before_execution') else 'missing_recording_or_startup_failure',joint60='unknown',joint_event_success=None);write(dest,out);return out
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];lo=np.array(layout['lower']);hi=np.array(layout['upper']);trace=run/'audit/action_trace.jsonl';q60=[];a60=[];steps=[];queries=[];hasher=hashlib.sha256()
    if trace.exists():
        with trace.open('rb') as f:
            for line in f:
                hasher.update(line);t=json.loads(line)
                if t['episode']!=ep:continue
                q60.append(t['qpos_post_step']);a60.append(t['full_target']);steps.append(t['physics_step']);queries.append(t['policy_queries'])
    q60=np.array(q60);a60=np.array(a60);steps=np.array(steps);queries=np.array(queries)
    with h5py.File(recordings[0]) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:];inside,good,speed=conditions(f)
    n=len(q);status=read(run/'status.json')
    summary=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {}
    terminal=next((item for item in summary.get('episodes',[]) if item['episode']==ep),{})
    complete=status.get('state') in ('executed','completed') and terminal.get('native_success') is not None
    source=SP/'signals'/f'{row["run"]}_{ep}.npz'
    x=dict(np.load(source)) if source.exists() else None
    if x is not None:
        meta=read(source.with_suffix('.json'));x['gap']=x['gap']-(RADII-np.array(meta['radii_m']))[None,:,None]
        assert np.array_equal(q,x['q']) and np.array_equal(a,x['a']),cid
    ev=events(run,ep) if (run/'policy.log').exists() else []
    strict_old=terminal.get('strict_audit',{})
    feat,starts=physical_features(x,good,inside,ev,layout) if x is not None else ([],[stable_starts(good[:,i]) for i in range(4)])
    confirmations=[s[0]+9 if s else None for s in starts];old_starts=[v.get('first_stable_start') for v in strict_old.get('events',[])]
    assert not old_starts or old_starts==[s[0] if s else None for s in starts],cid
    j20=window(q,a,lo,hi,names,TOLERANCE_RAD);j400=window(q[:400],a[:400],lo,hi,names,TOLERANCE_RAD)
    if not complete and j20['status']=='pass':j20['status']='unknown'
    if n<400 and j400['status']=='pass':j400['status']='unknown'
    jointdata={};aligned=False;formal=None;diagnostic=None;peak=None;ex=None
    if len(q60):
        assert np.array_equal(steps,np.arange(len(steps))),cid
        ex=np.maximum(np.maximum(lo-q60,q60-hi),0)
        observed=q60[2:3*(n-1):3]
        alignment_error=float(np.max(abs(q[1:]-observed))) if n>1 and observed.shape==q[1:].shape else float('inf')
        valid_queries=bool(np.all(queries>=1) and np.all(queries<=len(a)))
        cmd_error=float(np.max(abs(a60-a[queries-1]))) if valid_queries else float('inf')
        aligned=alignment_error<1e-7 and cmd_error<1e-7 and len(steps)>=3*(n-1)
        formal=joint_event(ex,q60,a60,steps,queries,names,lo,hi,TOLERANCE_RAD,'first');diagnostic=joint_event(ex,q60,a60,steps,queries,names,lo,hi,DIAGNOSTIC_RAD,'first');peak=joint_event(ex,q60,a60,steps,queries,names,lo,hi,TOLERANCE_RAD,'peak')
        jointdata=dict(first_formal=formal,first_diagnostic=diagnostic,peak=peak,alignment_max_rad=alignment_error,issued_command_alignment_max_rad=cmd_error,physics_steps=len(steps),trace_sha256=hasher.hexdigest(),initial_q_compliant=bool(np.maximum(np.maximum(lo-q[0],q[0]-hi),0).max()<=TOLERANCE_RAD),joint_spans=[dict(joint=name,formal_spans=blocks(ex[:,j]>TOLERANCE_RAD),diagnostic_spans=blocks(ex[:,j]>DIAGNOSTIC_RAD),formal_duration_s=float((ex[:,j]>TOLERANCE_RAD).sum()/60),peak_rad=float(ex[:,j].max())) for j,name in enumerate(names) if np.any(ex[:,j]>TOLERANCE_RAD)])
    first_confirm,second=confirmations[:2]
    retain=None if first_confirm is None or second is None else bool(first_confirm<second and inside[first_confirm:second+1,0].all())
    joint_prefix=None if second is None or not aligned else bool(jointdata['initial_q_compliant'] and (formal is None or formal['physics_step']>3*second-1))
    joint_success=None if not aligned or (second is None and not complete) else bool(first_confirm is not None and second is not None and first_confirm<second and retain and joint_prefix)
    stage_rows=ordered_exposure(confirmations,n,ex,formal,jointdata.get('initial_q_compliant'),aligned,complete)
    selected_events=[e for e in ev if e['skill_event'] in ['transition','prepare_ACT_handoff','bridge_measured_arrival','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','ACT_choice_revoked','route_selected']]
    def context(event):
        if event is None:return None
        t=event['issued_policy_tick'];owners=[e for e in selected_events if e.get('tick',n+1)<=t];c=dict(event,ownership_events_before_command=owners[-8:])
        if x is not None and t<n:
            c.update(nominal_finger_min_z_m=x['finger_min'][t,:,2].tolist(),object_centers_m=x['C'][t].tolist(),palm_centers_m=x['palm'][t,:,:3,3].tolist(),nominal_object_gaps_m=x['gap'][t].tolist(),following_error_before_command_max_rad=float(abs(q[t]-a[max(0,t-1)]).max()),object_speed_m_s=speed[t].tolist(),possible_contact='nominal proximity only; contact/force unavailable')
        observed=[e for e in ev if e.get('tick')==t and any(k in e for k in ['observation_age_ticks','age','age_ticks','center_m'])];c['same_tick_observation_events']=observed
        return c
    out=dict(base,status='complete' if complete else 'truncated',n=n,recording=str(recordings[0].relative_to(PROJECT)),strict_recompute_agrees=True,joint20_recompute=dict(J400=j400['status'],Jfull=j20['status']),joint60='fail' if formal else 'pass' if aligned and complete else 'unknown',joint60_data=jointdata,first_formal_context=context(formal),peak_context=context(peak),confirmations=confirmations,first_ball_retained_through_second=retain,compliant_through_second_confirmation=joint_prefix,joint_event_success=joint_success,violation_relative_to_second=classify_joint_delivery(None if formal is None else formal['physics_step'],second,aligned),physical_stages=feat,stage_exposure=stage_rows,ownership_transitions=selected_events,terminal_spatial_inside=inside[-1].tolist() if complete else None,last_observed_spatial_inside=inside[-1].tolist(),terminal_spatial_count=int(inside[-1].sum()) if complete else None,terminal_stable_mask=good[-10:].all(0).tolist(),retained_stages_is_not_spatial_count=True,camera_exposure_timestamp='unknown',force_or_contact='unavailable',limits='60Hz joints and20Hz object predicates; no claim of continuous between-step compliance or force identification')
    (SP/'series').mkdir(exist_ok=True);np.savez_compressed(SP/'series'/f'{row["study"]}_{cid}.npz',q60=q60,a60=a60,ex60=np.empty((0,len(names))) if ex is None else ex,physics_steps=steps,policy_queries=queries,inside=inside,good=good,speed=speed)
    write(dest,out);return out


def score_arrays(good,inside,release,withdraw,other_starts,H=360):
    good=np.asarray(good,dtype=bool);n=len(good)
    windows=[s for s in range(max(0,n-9)) if bool(np.all(good[s:s+10]))]
    first=windows[0] if windows else None
    out=dict(G360=first is not None and first+9<360,Q1='not_evaluated',H=H,n=n,first_stable_start=first)
    if n<H+40:return dict(out,reason='short/censored prefix; Q1 not evaluated')
    if first is None or first+9>=H:return dict(out,Q1='fail',reason='no stable first ball by H')
    if any(s is not None and s<first for s in other_starts):return dict(out,Q1='fail',reason='wrong order')
    if first in other_starts:return dict(out,Q1='unknown',reason='simultaneous first stable')
    if inside is None or release is None or withdraw is None:return dict(out,Q1='unknown',reason='release/withdrawal/retention evidence missing')
    if not all(inside[H:H+40]) or not all(good[H+30:H+40]):return dict(out,Q1='fail',reason='extended retention failed')
    qualified=[s for s in windows if s+9<H and all(release[s:s+10])]
    if not qualified:return dict(out,Q1='unknown',reason='cannot establish support-free ten-point stable window')
    w=next((i for i in range(qualified[0],H) if all(withdraw[i:min(i+10,n)])),None)
    if w is None:return dict(out,Q1='unknown',reason='measured withdrawal not established by H')
    if not all(release[H:H+40]):return dict(out,Q1='unknown',reason='possible hand support during retention')
    return dict(out,Q1='pass',reason='ordered stable, conservative geometry release/withdrawal and extended retention',released_stable_start=qualified[0],withdraw_tick=w,withdraw_seconds=w/20)


def audit_first_ball(recording,layout,H=360):
    up=PROJECT/'data/Bench2Dex';sys.path.insert(0,str(up));from success import condition_evaluator as ce,state_utils as su
    cfg=yaml.safe_load((up/'scenes/27_ball_box_loading.yaml').read_text());urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);bounds=hand_bounds(urdf)
    names=read(layout)['active_joint_names'];R=np.array([[0,-1,0],[1,0,0],[0,0,1]]);translation=np.array([.5,-.43,.75]);goodall=[];inall=[];centers=None
    with h5py.File(recording) as f:
        n=int(f['meta/frame_count'][()]);n=min(n,H+40);qs=f['robot/qpos'][:n]
        for stage in cfg['metrics']['stages']:
            cond=stage['success_condition'];zone=next(x for x in cond['conditions'] if x['type']=='object_in_container_zone');obj=zone['object'];box=zone['container'];op=f['objects/'+obj+'/pose_world'][:n];bp=f['objects/'+box+'/pose_world'][:n];vel=f['objects/'+obj+'/lin_vel_world'][:n];good=[];inside=[];C=[]
            for a,b,v in zip(op,bp,vel):
                if not np.isfinite(np.r_[a,b,v]).all() or abs(np.linalg.norm(a[3:])-1)>.005:raise ValueError('Invalid recorded xyzw')
                state={obj:dict(pose_world=a,lin_vel_world=v),box:dict(pose_world=b)}
                good.append(bool(ce.evaluate_condition_tree(cond,state,{'dt':.05})));inside.append(bool(ce.evaluate_condition_tree(zone,state,{'dt':.05})));C.append(R.T@(su.quat_rotate_vector(a,zone['object_center_offset'])-translation))
            goodall.append(good);inall.append(inside)
            if centers is None:centers=C
        cl=[];release=[];withdraw=[]
        for q,C in zip(qs,centers):
            d=dict(zip(names,map(float,q)));c=clearances(robot,bounds,d,C);cl.append(c)
            release.append(c['right']>0 and c['left']>0)
            withdraw.append(c['right']>.04 and np.linalg.norm(robot.pose(d)[:3,3]-C)>.15)
    other=[next((s for s in range(len(g)-9) if all(g[s:s+10])),None) for g in goodall[1:]]
    result=score_arrays(goodall[0],inall[0],release,withdraw,other,H)
    result.update(source='independent recorded truth + measured q/FK; no contacts; nominal collision-mesh AABB proxy',radius_upper_mm=55,geometry_error_mm=15,withdraw_clearance_mm=40,withdraw_palm_distance_mm=150,all_hand_links=len(bounds),recording_sha256=sha(recording),clearance_mm=[{k:v*1000 for k,v in c.items()} for c in cl],times='pre-action zero-based20Hz; xyzw recorded; base Rz90+[.5,-.43,.75]m')
    return result
