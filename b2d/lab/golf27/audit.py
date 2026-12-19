"""Original joint/strict event audit, output isolated to golf27."""
from b2d.lab.handoff27.audit import (Path,np,h5py,json,hashlib,LAB,PROJECT,read,write,sha,conditions,physical_features,stable_starts,window,TOLERANCE_RAD,DIAGNOSTIC_RAD,joint_event,ordered_exposure,classify_joint_delivery,events,RADII,blocks)
from .state import SP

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
    n=len(q);status=read(run/'status.json');complete=status.get('state')=='executed';source=SP/'signals'/f'{row["run"]}_{ep}.npz'
    x=dict(np.load(source)) if source.exists() else None
    if x is not None:
        meta=read(source.with_suffix('.json'));x['gap']=x['gap']-(RADII-np.array(meta['radii_m']))[None,:,None]
        assert np.array_equal(q,x['q']) and np.array_equal(a,x['a']),cid
    ev=events(run,ep) if (run/'policy.log').exists() else []
    strict_old=next((r.get('strict_audit',{}) for r in read(run/'audit/summary.json').get('episodes',[]) if r['episode']==ep),{})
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
        alignment_error=float(np.max(abs(q[1:]-q60[2:3*(n-1):3])))
        cmd_error=float(np.max(abs(a60-a[queries-1])))
        aligned=alignment_error<1e-7 and cmd_error<1e-7 and len(steps)>=3*(n-1)
        formal=joint_event(ex,q60,a60,steps,queries,names,lo,hi,TOLERANCE_RAD,'first');diagnostic=joint_event(ex,q60,a60,steps,queries,names,lo,hi,DIAGNOSTIC_RAD,'first');peak=joint_event(ex,q60,a60,steps,queries,names,lo,hi,TOLERANCE_RAD,'peak')
        jointdata=dict(first_formal=formal,first_diagnostic=diagnostic,peak=peak,alignment_max_rad=alignment_error,issued_command_alignment_max_rad=cmd_error,physics_steps=len(steps),trace_sha256=hasher.hexdigest(),initial_q_compliant=bool(np.maximum(np.maximum(lo-q[0],q[0]-hi),0).max()<=TOLERANCE_RAD),joint_spans=[dict(joint=name,formal_spans=blocks(ex[:,j]>TOLERANCE_RAD),diagnostic_spans=blocks(ex[:,j]>DIAGNOSTIC_RAD),formal_duration_s=float((ex[:,j]>TOLERANCE_RAD).sum()/60),peak_rad=float(ex[:,j].max())) for j,name in enumerate(names) if np.any(ex[:,j]>TOLERANCE_RAD)])
    first_confirm,second=confirmations[:2]
    retain=None if first_confirm is None or second is None else bool(inside[first_confirm:second+1,0].all())
    joint_prefix=None if second is None or not aligned else bool(jointdata['initial_q_compliant'] and (formal is None or formal['physics_step']>3*second-1))
    joint_success=None if not aligned else bool(first_confirm is not None and second is not None and first_confirm<second and retain and joint_prefix)
    stage_rows=ordered_exposure(confirmations,n,ex,formal,jointdata.get('initial_q_compliant'),aligned,complete)
    selected_events=[e for e in ev if e['skill_event'] in ['transition','prepare_ACT_handoff','bridge_measured_arrival','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','ACT_choice_revoked','route_selected']]
    def context(event):
        if event is None:return None
        t=event['issued_policy_tick'];owners=[e for e in selected_events if e.get('tick',n+1)<=t];c=dict(event,ownership_events_before_command=owners[-8:])
        if x is not None and t<n:
            c.update(nominal_finger_min_z_m=x['finger_min'][t,:,2].tolist(),object_centers_m=x['C'][t].tolist(),palm_centers_m=x['palm'][t,:,:3,3].tolist(),nominal_object_gaps_m=x['gap'][t].tolist(),following_error_before_command_max_rad=float(abs(q[t]-a[max(0,t-1)]).max()),object_speed_m_s=speed[t].tolist(),possible_contact='nominal proximity only; contact/force unavailable')
        observed=[e for e in ev if e.get('tick')==t and any(k in e for k in ['observation_age_ticks','age','age_ticks','center_m'])];c['same_tick_observation_events']=observed
        return c
    out=dict(base,status='complete' if complete else 'truncated',n=n,recording=str(recordings[0].relative_to(PROJECT)),strict_recompute_agrees=True,joint20_recompute=dict(J400=j400['status'],Jfull=j20['status']),joint60='fail' if formal else 'pass' if aligned and complete else 'unknown',joint60_data=jointdata,first_formal_context=context(formal),peak_context=context(peak),confirmations=confirmations,first_ball_retained_through_second=retain,compliant_through_second_confirmation=joint_prefix,joint_event_success=joint_success,violation_relative_to_second=classify_joint_delivery(None if formal is None else formal['physics_step'],second,aligned),physical_stages=feat,stage_exposure=stage_rows,ownership_transitions=selected_events,terminal_spatial_inside=inside[-1].tolist(),terminal_spatial_count=int(inside[-1].sum()),terminal_stable_mask=good[-10:].all(0).tolist(),retained_stages_is_not_spatial_count=True,camera_exposure_timestamp='unknown',force_or_contact='unavailable',limits='60Hz joints and20Hz object predicates; no claim of continuous between-step compliance or force identification')
    (SP/'series').mkdir(exist_ok=True);np.savez_compressed(SP/'series'/f'{row["study"]}_{cid}.npz',q60=q60,a60=a60,ex60=np.empty((0,len(names))) if ex is None else ex,physics_steps=steps,policy_queries=queries,inside=inside,good=good,speed=speed)
    write(dest,out);return out
