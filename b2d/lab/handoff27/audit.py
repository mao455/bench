"""Read original 20/60 Hz records; emit new-study evidence without changing old scores."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib,json,sys,time
import h5py,numpy as np,yaml
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha,digest,verify_framework
from b2d.lab.choice27.joints import TOLERANCE_RAD,DIAGNOSTIC_RAD,window
from b2d.lab.attempt27.signals import ORDER,RADII,blocks
from b2d.lab.reach27.geometry import events
SP=LAB/'studies/handoff27'
OLD=LAB/'studies/attempt27'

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

def inventory():
    result=[];scores={r['card_id']:r for r in lines(OLD/'results.jsonl')}
    for c in lines(OLD/'experiments.jsonl'):
        result.append(dict(card=c['id'],study='attempt27',run=c['run_id'],layout=c['episodes'][0],registration=c,score=scores[c['id']]))
    cs={r['card_id']:r for r in lines(LAB/'studies/choice27/results.jsonl')}
    for name in ['C035','C036']:
        c=read(LAB/'studies/choice27/cards'/f'{name}.json');result.append(dict(card=name,study='choice27',run=c['run_id'],layout=c['episodes'][0],registration=c,score=cs.get(name,{})))
    unique={}
    for r in result:
        key=(r['run'],r['layout'])
        if key in unique:unique[key]['aliases'].append(r['card'])
        else:unique[key]=dict(r,aliases=[r['card']])
    return list(unique.values())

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
    n=len(q);status=read(run/'status.json');complete=status.get('state')=='executed';source=OLD/'signals'/f'{row["run"]}_{ep}.npz'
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

def summarize(rows):
    a=[r for r in rows if r['study']=='attempt27'];s9=[r for r in a if r['selection']=='S009'];matrix=Counter((r['score'].get('Q1')=='pass' and r['score'].get('M')=='pass',r['score'].get('Jfull')) for r in s9);ret=[r for r in a if (r['score'].get('retained_stages') or 0)>=2];success=[r for r in a if r.get('joint_event_success') is True]
    out=dict(allocations=len(a),merged_records=len(rows),S009_intersection=[dict(Q1_M=k[0],Jfull=k[1],count=v) for k,v in matrix.items()],S009_Q1_M_J400=sum(r['score'].get('Q1')=='pass' and r['score'].get('M')=='pass' and r['score'].get('J400')=='pass' for r in s9),retained_at_least2=len(ret),retained2_jointfull_fail=sum(r['score'].get('Jfull')=='fail' for r in ret),retained2_first_violation_relation=dict(Counter(r.get('violation_relative_to_second','unknown') for r in ret)),joint_event_success_cards=[r['card'] for r in success],joint_event_success_count=len(success),joint_event_unknown=sum(r.get('joint_event_success') is None for r in a),second_delivery_confirmed=sum(r.get('confirmations',[None,None])[1] is not None for r in a),second_stage_compliant_entry=sum(len(r.get('stage_exposure',[]))>1 and r['stage_exposure'][1].get('entered_compliant') is True for r in a),joint20_ledger_mismatches=[r['card'] for r in a if r.get('joint20_recompute') and any(r['joint20_recompute'][k]!=r['score'].get(k) for k in ['J400','Jfull'])],scope='all70 allocations retained,72 unique records including C035/C036; original20HzJ remains separate from recomputed60HzJ')
    phases=[]
    for stage in range(4):
        v=[(r,p) for r in a for p in r.get('stage_exposure',[]) if p['stage']==stage and 'exposure_s'in p];time_=sum(p['exposure_s'] for r,p in v);legal=[(r,p) for r,p in v if p['entered_compliant'] is True];legal_time=sum(p['exposure_s'] for r,p in legal)
        phases.append(dict(stage=stage,entered=len(v),entered_compliant=len(legal),confirmed=sum(p['delivered'] for r,p in v),confirmed_from_compliant_entry=sum(p['delivered'] for r,p in legal),new_violation=sum(p['new_first_violation'] for r,p in legal),exposure_s=time_,compliant_entry_exposure_s=legal_time,anomaly_onsets=sum(p['anomaly_onsets'] or 0 for r,p in v),onsets_per_second=sum(p['anomaly_onsets'] or 0 for r,p in v)/time_ if time_ else None,uncompleted=sum(not p['delivered'] for r,p in v),censored=sum(p['status']=='censored' for r,p in v)))
    out['stage_denominators']=phases;write(SP/'audit_summary.json',out);print(json.dumps(out,ensure_ascii=False,indent=2));return out

def main():
    SP.mkdir(exist_ok=True);(SP/'records').mkdir(exist_ok=True)
    source_files=[OLD/n for n in ['authorization.json','experiments.jsonl','results.jsonl','evidence.jsonl','selections.jsonl','problem_evidence.json']]
    manifest={str(p.relative_to(PROJECT)):sha(p) for p in source_files};auth=SP/'authorization.json'
    if not auth.exists():write(auth,dict(study='handoff27',mode='offline_only',simulation_authorized=False,simulation_budget=0,clock_started_at=None,training_authorized=False,official_authorized=False,holdout_authorized=False,parent_revision='f16638f905b081b534c172b14972c50276ab24ed',source='user handoff27 instruction; prior attempt27 window closed'))
    write(SP/'input_manifest.json',dict(files=manifest,framework=verify_framework(),deduplication_key=['run','layout'],original_studies_read_only=True))
    rows=[]
    for r in inventory():
        path=SP/'records'/f'{r["study"]}_{r["card"]}.json'
        out=read(path) if path.exists() else audit_record(r);rows.append(out)
        print(r['card'],out['status'],out.get('confirmations'),out.get('violation_relative_to_second'),out.get('joint_event_success'),flush=True)
    write(SP/'records.json',rows);summarize(rows)
    assert manifest=={str(p.relative_to(PROJECT)):sha(p) for p in source_files},'Old evidence changed'

if __name__=='__main__':main()
