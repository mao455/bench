"""Align proposed, issued and measured actions within the same intervention window."""
from collections import Counter
import numpy as np
from b2d.lab.core import LAB, lines
from .geometry import events
from .state import SP
from .decisions import sustained_first

GRASP_STAGES={'preshape','open_over_target','approach','close','trial_lift','transport_raise','transport','release','withdraw'}


def command_rows(run,episode):
    for relative in ('audit/decisions.jsonl','audit/golf27_layers.jsonl','audit/attempt27_layers.jsonl'):
        rows=[row for row in lines(run/relative) if row.get('episode')==episode and row.get('issued') is not None]
        if rows:return rows
    return []


def rejection_reasons(value):
    if isinstance(value,dict):
        reason=value.get('reason')
        if isinstance(reason,str):yield reason
        for key in ('records','rejections','connections','suffix_failure','path','stages','path_attempts'):
            if key in value:yield from rejection_reasons(value[key])
    elif isinstance(value,list):
        for child in value:yield from rejection_reasons(child)
    elif isinstance(value,str):yield value


def segment_telemetry(event_rows,layer_rows,q60=None,physics_steps=None):
    layers={row.get('tick',row.get('query',1)-1):row for row in layer_rows}
    domains=[row for row in event_rows if row.get('skill_event')=='mesh27_domain']
    controls=[row for row in event_rows if row.get('skill_event')=='mesh27_control']
    controls.sort(key=lambda row:row['tick'])
    available=[row for row in domains if row.get('status')=='refined_route_available' or
        (row.get('status')=='nominal_route_available' and any(stage.get('name')=='close' for stage in (row.get('selected_route') or {}).get('waypoints',[])))]
    def attempt_at(event):
        report=layers.get(event['tick'],{}).get('controller',{})
        routes=[row for row in available if row['tick']<=event['tick']]
        return event.get('attempt',report.get('attempt',f"route@{routes[-1]['tick']}" if routes else 'unresolved'))
    controls=[dict(event,attempt=attempt_at(event)) for event in controls]
    interventions=[];unknown=[];blocked=[];arrived=[]
    for event in controls:
        tick=event['tick'];stage=event.get('stage')
        preceding=[row for row in domains if row['tick']<=tick]
        current_route=max(preceding,key=lambda row:row['tick']) if preceding else None
        if current_route is None or current_route not in available:continue
        if stage=='approach' and event.get('phase_complete') is True and event.get('measured_arm_arrived') is True and event.get('current_measured_compliant') is True:
            report=layers.get(tick,{}).get('controller',{})
            if report.get('owner')=='independent_golf' and any(row['tick']<=tick for row in available):
                arrived.append(dict(tick=tick,attempt=event['attempt']))
        if stage not in GRASP_STAGES or event.get('status') not in ('executing','finished'):continue
        row=layers.get(tick,{})
        proposal=event.get('candidate_command')
        issued=row.get('issued');previous=row.get('last_command',event.get('parent_command'))
        if proposal is None or issued is None or previous is None or row.get('q') is None:
            unknown.append(tick);continue
        proposal=np.asarray(proposal);issued=np.asarray(issued);previous=np.asarray(previous)
        if proposal.shape!=issued.shape or issued.shape!=previous.shape:
            unknown.append(tick);continue
        intended=abs(proposal-previous)>1e-7
        accepted=abs(proposal-issued)<=1e-6
        indices=np.flatnonzero(intended&accepted&(abs(issued-previous)>1e-7))
        if np.any(intended&~accepted):blocked.append(tick)
        if not len(indices):continue
        interventions.append(dict(tick=tick,stage=stage,attempt=event['attempt'],
            indices=indices.tolist(),direction=np.sign(issued-previous).tolist(),
            names=row.get('names',[]),q=row['q'],proposal=proposal.tolist(),issued=issued.tolist(),
            protection=row.get('controller',{}).get('guard'),motion_onset_step=None,responses=[]))
    aligned=q60 is not None and np.asarray(q60).ndim==2
    if aligned:
        measured=np.asarray(q60)
        steps=np.arange(len(measured)) if physics_steps is None else np.asarray(physics_steps)
        aligned=np.array_equal(steps,np.arange(len(measured)))
    if aligned:
        for intervention in interventions:
            start=3*intervention['tick'];end=min(len(measured),start+15)
            later=[event['tick'] for event in controls if event['tick']>intervention['tick'] and
                (event.get('stage')!=intervention['stage'] or event['attempt']!=intervention['attempt'])]
            if later:end=min(end,3*min(later))
            for index in intervention['indices']:
                stop=end
                for row in layer_rows:
                    tick=row.get('tick',row.get('query',1)-1)
                    if tick<=intervention['tick']:continue
                    report=row.get('controller',{})
                    if report.get('attempt',intervention['attempt'])!=intervention['attempt']:
                        stop=min(stop,3*tick)
                    if report.get('stage') not in (None,intervention['stage'],'second_'+intervention['stage']):
                        stop=min(stop,3*tick)
                    issued=row.get('issued');prior=row.get('last_command')
                    if issued is not None and prior is not None and abs(issued[index]-prior[index])>1e-7:
                        stop=min(stop,3*tick)
                if start>=stop:continue
                response=(measured[start:stop,index]-intervention['q'][index])*intervention['direction'][index]
                onset=sustained_first(response>.03,3)
                if onset is not None:
                    step=start+onset
                    intervention['responses'].append(dict(joint=index,
                        name=intervention['names'][index] if index<len(intervention['names']) else None,
                        motion_onset_step=step,response_window=[start,stop]))
                    old=intervention['motion_onset_step']
                    if old is None or step<old:
                        intervention.update(motion_onset_step=step,motion_joint=index,response_window=[start,stop])
    measured=[row for row in interventions if row['motion_onset_step'] is not None]
    closing=[row for row in measured if row['stage']=='close' and
        any(response['name'] and 'finger' in response['name'] for response in row['responses'])]
    held=[row['tick'] for row in controls if row.get('held_witness') is True and row.get('holding',{}).get('state','held')=='held']
    failures=[dict(id=str(row['tick']),attempt=row['attempt'],kind='load_lost',phase=row.get('stage'),physics_step=3*row['tick']-1,is_failure=True)
              for row in controls if row.get('status')=='aborted' and row.get('reason')=='load_lost' and row.get('holding',{}).get('state')=='lost']
    arrival_count=len({row['attempt'] for row in arrived}) if arrived or not available or any('phase_complete' in row for row in controls) else None
    attempts=[]
    for attempt in dict.fromkeys(row['attempt'] for row in controls):
        selected=[row for row in controls if row['attempt']==attempt]
        attempts.append(dict(attempt=attempt,
            arrivals=int(any(row['attempt']==attempt for row in arrived)) if arrival_count is not None else None,
            measured_motion=sum(row['attempt']==attempt for row in measured) if aligned else None,
            motion_onset_step=min((row['motion_onset_step'] for row in measured if row['attempt']==attempt),default=None),
            measured_closure_ticks=[row['tick'] for row in closing if row['attempt']==attempt],
            trial_lift_ticks=[row['tick'] for row in selected if row.get('stage')=='trial_lift'],
            physical_events=[row for row in failures if row['attempt']==attempt],empty_lift=None))
    return dict(arrivals=arrival_count,arrival_events=arrived,
        refined_route_available=len(available),changed_commands=len(interventions),
        first_command_tick=interventions[0]['tick'] if interventions else None,
        owned_command_ticks=[row['tick'] for row in interventions],unverified_control_ticks=unknown,
        domain_status=dict(Counter(row.get('status') for row in domains)),
        route_rejections=dict(Counter(reason for row in domains for reason in rejection_reasons(row.get('route_report',{})))),
        interventions=interventions,attempts=attempts,measured_motion=len(measured) if aligned else None,motion_onset_step=min((row['motion_onset_step'] for row in measured),default=None),
        measured_closure_ticks=[row['tick'] for row in closing],
        close_ticks=[row['tick'] for row in controls if row.get('stage')=='close'],
        trial_lift_ticks=[row['tick'] for row in controls if row.get('stage')=='trial_lift'],
        held_ticks=held,protection_blocked_ticks=blocked,physical_events=failures,
        execution_failures=[dict(tick=row['tick'],stage=row.get('stage'),reason=row.get('reason')) for row in controls if row.get('status')=='aborted'],
        motion_evidence_available=aligned,scope='same joint/direction/stage, three physical steps >0.03rad; max15steps; new intervention ends attribution')


def telemetry(card,record):
    run=LAB/'runs'/card['run_id'];episode=card['episodes'][0]
    event_rows=events(run,episode) if (run/'policy.log').exists() else []
    layers=command_rows(run,episode)
    path=SP/'series'/f"golf27_{card['id']}.npz"
    series=dict(np.load(path)) if path.exists() else {}
    result=segment_telemetry(event_rows,layers,series.get('q60'),series.get('physics_steps'))
    count=record.get('n',1190)
    ticks=[row.get('tick',row.get('query',1)-1) for row in layers]
    timeline_complete=(type(count) is int and 0<count<=1190 and ticks==list(range(count)))
    phases_complete=timeline_complete and all(row.get('controller',{}).get('stage') is not None for row in layers)
    physics_complete=result['motion_evidence_available'] and len(series.get('q60',[]))>=3*count
    result['coverage_complete']=record.get('status')=='complete' and phases_complete and bool(event_rows) and physics_complete
    result['coverage']=dict(policy_ticks=len(ticks),expected_ticks=count,timeline_complete=timeline_complete,
        phase_records_complete=phases_complete,physics_complete=physics_complete)
    if not result['coverage_complete']:
        if result['arrivals']==0:result['arrivals']=None
        if result['measured_motion']==0:result['measured_motion']=None
    result['empty_lift']=None
    signal_path=SP/'signals'/f"{card['run_id']}_{episode}.npz"
    data=dict(np.load(signal_path)) if signal_path.exists() else None
    for attempt in result['attempts']:
        ticks=attempt['trial_lift_ticks']
        attempt['coverage_complete']=result['coverage_complete']
        if (data is not None and ticks and max(ticks)<min(len(data['C']),len(data['palm'])) and
            ticks==list(range(min(ticks),max(ticks)+1))):
            first,last=min(ticks),max(ticks)
            if not np.isfinite(data['C'][first:last+1,1]).all() or not np.isfinite(data['palm'][first:last+1,0]).all():continue
            palm_rise=float(data['palm'][last,0,2,3]-data['palm'][first,0,2,3])
            ball_rise=float(np.max(data['C'][first:last+1,1,2]-data['C'][first,1,2]))
            attempt.update(palm_rise_m=palm_rise,ball_rise_m=ball_rise)
            if palm_rise>=.04:
                attempt['empty_lift']=ball_rise<.02
                if attempt['empty_lift']:
                    rises=data['palm'][first:last+1,0,2,3]-data['palm'][first,0,2,3]
                    first_observed=first+int(np.flatnonzero(rises>=.04)[0])
                    failure=dict(id=card['id']+':empty_lift:'+str(attempt['attempt']),attempt=attempt['attempt'],kind='empty_lift',phase='trial_lift',
                        physics_step=3*first_observed-1,observation_tick=first_observed,is_failure=True,
                        earliest_decision='contact_support_prediction')
                    attempt['physical_events'].append(failure)
                    result['physical_events'].append(failure)
    witnessed=[row['empty_lift'] for row in result['attempts'] if row['empty_lift'] is not None]
    result['empty_lift']=any(witnessed) if witnessed else None
    fault=record.get('joint60_data',{}).get('first_formal')
    if fault:
        result['physical_events'].append(dict(id=card['id']+':joint',kind='joint_limit:'+fault['joint'],phase='measured_joint_window',physics_step=fault['physics_step'],is_failure=True,earliest_decision='joint_following_and_pressure'))
    observed_stages={event.get('stage') for event in event_rows if event.get('skill_event')=='mesh27_control'}
    positive=dict(view=any(event.get('skill_event') in ('independent_view_scan','independent_refinement_view') for event in event_rows),
        route=result['refined_route_available']>0,arrival=bool(result['arrivals']),
        command=bool(result['changed_commands']),response=bool(result['measured_motion']),
        closure=bool(result['measured_closure_ticks']),trial_lift=bool(result['trial_lift_ticks']),
        held=bool(result['held_ticks']),transport=bool(observed_stages&{'transport','transport_raise'}),
        delivery=record.get('joint_event_success') is True)
    result['stage_evidence']={name:'observed' if value else 'not_observed' if result['coverage_complete'] else 'unknown' for name,value in positive.items()}
    if result['arrivals'] is None:result['stage_evidence']['arrival']='unknown'
    if result['empty_lift'] is True:result['stage_evidence']['held']='observed_failure'
    return result
