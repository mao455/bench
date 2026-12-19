"""Verify the direct preload intervention, independently of shared segment ownership."""
import sys,copy
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha,LabError
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from b2d.lab.handoff27.research_loop import discrimination,decide
from .state import SP
from .decisions import sustained_first
from .decision_scope_v2 import as_of


def register_contract(bid='G010'):
    path=SP/'evidence'/f'{bid}_preload_observation_contract.json'
    if path.exists():return read(path)
    b=read(SP/'batches'/f'{bid}.json')
    if any((LAB/'runs'/c['run_id']/'status.json').exists() for c in b['cards'] if c['arm']=='B'):raise LabError('Cannot preregister after a B run starts')
    value=dict(batch=bid,batch_sha256=sha(SP/'batches'/f'{bid}.json'),registered_before_B_executor=True,command_threshold_rad=.03,physical_threshold_rad=.03,persistence_physics_steps=3,minimum_lead_physics_steps=6,object_lift_m=.025,empty_object_max_rise_m=.010,discrimination=dict(registered_before_observation=True,observable='direct_preload_outcome',preferred_values=['compliant_ball_lift','joint_second_confirmed'],alternative_values=['early_extra_motion_empty_lift','violation_before_delivery'],preferred_method='validate_hold_or_successor',alternative_method='relocalize_or_rebuild_capture_feedback'),scope='within-run verified extra commands, measured motion and outcomes; randomized layouts do not establish matched-state causal effect')
    write(path,value);return value


def one(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];record_path=SP/'records'/f'golf27_{cid}.json'
    if not record_path.exists():raise LabError('Await completed normal harvest')
    record=read(record_path);ev=events(run,card['episodes'][0]);entry=next((e for e in ev if e['skill_event']=='mesh27_domain' and e.get('selected_route') is not None),None);result=dict(card=cid,arm=card['arm'],record_sha256=sha(record_path),direct_preload=False,arrived_close=False,first_command_tick=None,first_30mrad_tick=None,early_extra_motion=None,scope='direct preload only; common segment control is not an intervention count')
    if entry is None:result['status']='segment_not_reached'
    elif 'preload_reference_route' not in entry['selected_route']:result['status']='reference_arm_or_preload_not_admitted'
    else:
        controls=[e for e in ev if e['skill_event']=='mesh27_control' and e.get('stage')=='close' and e.get('status') in ['executing','finished']]
        if not controls:result['status']='preload_planned_close_not_reached'
        else:
            root=Path(card['snapshot'])/Path(card['candidate']).relative_to(PROJECT);sys.path.insert(0,str(root));from robot import Robot
            from mesh_skill import Segment
            route=entry['selected_route'];reference=route['preload_reference_route'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};geometry=Geometry();robot=Robot(URDF);grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];close_start=controls[0]['tick'];line_start=np.array(layers[close_start]['last_command']);rows=[];previous_fraction=0.
            for control in controls:
                t=control['tick'];e=layers[t];p=SimpleNamespace(t=t+1,layout=layout,robot=robot,routes=SimpleNamespace(geometry=geometry),last_target=np.array(e['last_command']));obs=SimpleNamespace(q=np.array(e['q']));outputs=[]
                for candidate,is_actual in [(reference,False),(route,True)]:
                    skill=Segment(copy.deepcopy(candidate),entry['tick'],grasp);skill.index=next(i for i,w in enumerate(candidate['waypoints']) if w['name']=='close');skill.age=t-close_start;skill.total_age=t-entry['tick'];skill.line_index=skill.index;skill.line_start=line_start.copy();direction=np.array(candidate['waypoints'][skill.index]['q'])-line_start;skill.line_fraction=previous_fraction if is_actual else float(np.clip(np.dot(p.last_target-line_start,direction)/max(1e-12,direction@direction),0.,1.));target,report=skill.step(p,obs);outputs.append((target,report))
                previous_fraction=control.get('path_fraction',previous_fraction);error=float(np.max(abs(outputs[1][0]-e['issued'])));delta=outputs[1][0]-outputs[0][0];rows.append(dict(tick=t,actual_reconstruction_error_rad=error,difference_rad=float(np.max(abs(delta))),changed_joints=[layout.names[i] for i in np.flatnonzero(abs(delta)>1e-7)],actual_status=outputs[1][1]['status']))
            verified=all(r['actual_reconstruction_error_rad']<=1e-6 for r in rows);first=next((r['tick'] for r in rows if r['difference_rad']>1e-7),None) if verified else None;large=next((r['tick'] for r in rows if r['difference_rad']>=.03),None) if verified else None;trial=next((e['tick'] for e in ev if e['skill_event']=='mesh27_control' and e.get('stage')=='trial_lift'),None);old_goal=np.array(next(w['q'] for w in reference['waypoints'] if w['name']=='close'));new_goal=np.array(next(w['q'] for w in route['waypoints'] if w['name']=='close'));idx=np.flatnonzero(abs(new_goal-old_goal)>1e-7);motion=None
            if first is not None and len(idx):
                q=np.load(SP/'series'/f'golf27_{cid}.npz')['q60'];start=3*first;extra=(q[start:,idx]-old_goal[idx])*np.sign(new_goal[idx]-old_goal[idx]);at=sustained_first((extra>.03).any(1),3);motion=None if at is None else start+at
            result.update(status='direct_command_verified' if first is not None else 'reconstruction_unknown' if not verified else 'planned_preload_no_final_change',direct_preload=first is not None,arrived_close=True,first_command_tick=first,first_30mrad_tick=large,actual_extra_motion_step=motion,trial_start_tick=trial,early_extra_motion=None if trial is None or motion is None else motion+6<=3*trial,rows=rows,source_layer_sha256=sha(run/'audit/attempt27_layers.jsonl'),motion_scope='measured q beyond the old nominal closed target, not a same-state causal estimate or force measurement')
    from .segment_failure_audit import analyze
    physical_path=SP/'segment_failures'/f'{cid}.json';physical=read(physical_path) if physical_path.exists() else analyze(cid);trial=next((b for b in physical['blocks'] if b['stage']=='trial_lift'),None);fault=record.get('joint60_data',{}).get('first_formal');step=None if fault is None else fault['physics_step'];trial_legal=None if trial is None else bool(record.get('joint60_data',{}).get('initial_q_compliant') is True and (step is None or step>3*trial['post_frame']-1));result.update(physical_signature=physical['signature'],trial=trial,joint_second=record.get('joint_event_success'),joint60=record.get('joint60'),first_formal_step=step,trial_compliant_from_initial=trial_legal)
    dest=SP/'preload_audits'/f'{cid}.json'
    if dest.exists() and read(dest)!=result:raise LabError('Direct preload audit drift; explicit revision required')
    if not dest.exists():write(dest,result)
    return result


def observed_outcome(candidate):
    if any(r['joint_second'] is True for r in candidate):return 'joint_second_confirmed'
    if any(r['direct_preload'] and r['trial'] and r['trial']['object_max_rise_m']>=.025 and r.get('trial_compliant_from_initial') is True for r in candidate):return 'compliant_ball_lift'
    if any(r['direct_preload'] and r.get('first_formal_step') is not None and r.get('first_command_tick') is not None and r['first_formal_step']>=3*r['first_command_tick'] for r in candidate):return 'violation_before_delivery'
    direct=[r for r in candidate if r['direct_preload']]
    if direct and any(r['early_extra_motion'] is True for r in direct) and all(r['physical_signature']=='palm_lift_without_object_lift' for r in direct):return 'early_extra_motion_empty_lift'
    return None


def review(bid):
    contract=read(SP/'evidence'/f'{bid}_preload_observation_contract.json');batch_path=SP/'batches'/f'{bid}.json';b=read(batch_path)
    if sha(batch_path)!=contract['batch_sha256']:raise LabError('Preregistered batch changed')
    if any(not (SP/'records'/f'golf27_{c["id"]}.json').exists() for c in b['cards']):return dict(state='awaiting_complete_batch')
    rows=[one(c['id']) for c in b['cards']];candidate=[r for r in rows if r['arm']=='B'];outcome=observed_outcome(candidate)
    d=discrimination(contract['discrimination'],{'direct_preload_outcome':outcome});original=read(SP/'batch_reviews'/f'{bid}.json');entry=copy.deepcopy(original['entry']);entry.update(arrivals=sum(r['arrived_close'] for r in candidate),changed_commands=sum(r['direct_preload'] for r in candidate),discrimination=d);history=[]
    for row in as_of([read(p) for p in sorted((SP/'auto_history').glob('*.json'))],bid):
        if sha(PROJECT/row['source'])!=row['source_sha256']:raise LabError('Historical review drift')
        if row['mechanism']==b['plan']['mechanism_key'] and row['batch']!=bid:history.append(row['entry'])
    result=dict(batch=bid,source_sha256=sha(SP/'batch_reviews'/f'{bid}.json'),contract_sha256=sha(SP/'evidence'/f'{bid}_preload_observation_contract.json'),rows=rows,outcome=outcome,discrimination=d,entry=entry,decision=decide([*history,entry]),original_entry_retained=original['entry'],scope=contract['scope']);dest=SP/'preload_audits'/f'{bid}_review_v2.json'
    if dest.exists() and read(dest)!=result:raise LabError('Immutable direct review changed')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['register','one','review']);p.add_argument('id');a=p.parse_args();r=register_contract(a.id) if a.operation=='register' else one(a.id) if a.operation=='one' else review(a.id);print(r)
