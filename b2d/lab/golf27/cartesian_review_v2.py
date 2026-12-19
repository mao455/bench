"""Direct approach review v2 also preserves startup faults without inventing motion."""
import sys,copy
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines,LabError
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from b2d.lab.handoff27.research_loop import discrimination,assess_handoff,decide,first_physical_failure
from .decisions import sustained_first
from .state import SP

def classify(rows):
    if any(r['joint_second'] is True for r in rows):return 'joint_second_confirmed'
    for r in rows:
        if not r['direct_command'] or not r.get('trial'):continue
        if r['trial']['object_max_rise_m']>=.025 and r['trial_compliant']:return 'compliant_ball_lift'
        orientation=r.get('approach_orientation_max_rad')
        if r.get('early_motion') is True and orientation is not None and orientation<=.08 and r['trial']['object_max_rise_m']<.010 and r['trial']['palm_rise_m']>=.025:return 'controlled_descent_empty_lift'
    return None

def one(card):
    run=LAB/'runs'/card['run_id'];record_path=SP/'records'/f'golf27_{card["id"]}.json';record=read(record_path);
    if record.get('status')!='complete':return dict(card=card['id'],arm=card['arm'],joint_second=None,record_sha256=sha(record_path),arrived=False,direct_command=False,first_tick=None,early_motion=None,status='runtime_fault_no_complete_trajectory',trial=None,first_fault=None,trial_compliant=False)
    ev=events(run,card['episodes'][0]);entry=next((e for e in ev if e.get('selected_route',{}).get('approach_intervention')),None)
    row=dict(card=card['id'],arm=card['arm'],joint_second=record.get('joint_event_success'),record_sha256=sha(record_path),arrived=False,direct_command=False,first_tick=None,early_motion=None,status='no_admitted_cartesian_route')
    if entry is not None:
        route=entry['selected_route'];reference=route['cartesian_reference_route'];index=next(i for i,(a,b) in enumerate(zip(reference['waypoints'],route['waypoints'])) if np.max(abs(np.array(a['q'])-b['q']))>1e-7 or b.get('cartesian_nodes'));stage=route['waypoints'][index]['name'];control=next((e for e in ev if e['skill_event']=='mesh27_control' and e['stage']==stage),None)
        if control is None:row['status']='changed_stage_not_reached'
        else:
            root=Path(card['snapshot'])/Path(card['candidate']).relative_to(PROJECT);sys.path.insert(0,str(root))
            from robot import Robot
            from cartesian_skill import Segment as Candidate
            from mesh_skill import Segment as Reference
            t=control['tick'];layer=next(e for e in lines(run/'audit/attempt27_layers.jsonl') if e['tick']==t);layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));robot=Robot(URDF);geometry=Geometry();p=SimpleNamespace(t=t+1,layout=layout,last_target=np.array(layer['last_command']),robot=robot,routes=SimpleNamespace(geometry=geometry));obs=SimpleNamespace(q=np.array(layer['q']));grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];out=[]
            for cls,plan in [(Reference,reference),(Candidate,route)]:
                skill=cls(copy.deepcopy(plan),entry['tick'],grasp);skill.index=index;skill.total_age=t-entry['tick'];out.append(skill.step(p,obs)[0])
            error=float(np.max(abs(out[1]-layer['issued'])));delta=out[1]-out[0];idx=np.flatnonzero(abs(delta)>1e-7);direct=bool(error<=1e-6 and len(idx));q60=np.load(SP/'series'/f'golf27_{card["id"]}.npz')['q60'];motion=None
            if direct:
                moved=(q60[3*t:,idx]-np.asarray(layer['q'])[idx])*np.sign(delta[idx]);at=sustained_first((moved>.03).any(1),3);motion=None if at is None else 3*t+at
            approach=[e for e in ev if e['skill_event']=='mesh27_control' and e['stage']=='approach'];orientation=None
            if approach:
                angles=[];R=np.array(route['orientation'])
                for q in q60[max(0,3*approach[0]['tick']-1):3*(approach[-1]['tick']+1)]:angles.append(Rotation.from_matrix(R.T@robot.pose(dict(zip(layout.names,q)))[:3,:3]).magnitude())
                orientation=float(max(angles)) if angles else None
            row.update(arrived=True,direct_command=direct,first_tick=t,actual_reconstruction_error_rad=error,first_command_difference_rad=float(np.max(abs(delta))),motion_step=motion,approach_orientation_max_rad=orientation,status='verified_direct_command' if direct else 'direct_command_unknown',scope='same legal first-boundary input; actual movement is not a matched causal response; nominal FK orientation and randomized layout outcomes remain separate')
    from .segment_failure_audit import analyze
    physical_path=SP/'segment_failures'/f'{card["id"]}.json';physical=read(physical_path) if physical_path.exists() else analyze(card['id']);trial=next((b for b in physical['blocks'] if b['stage']=='trial_lift'),None);fault=record.get('joint60_data',{}).get('first_formal');step=None if fault is None else fault['physics_step'];row.update(trial=trial,first_fault=fault,trial_compliant=bool(trial and record.get('joint60_data',{}).get('initial_q_compliant') is True and (step is None or step>3*trial['post_frame']-1)))
    if trial and row.get('motion_step') is not None:row['early_motion']=row['motion_step']+6<=3*trial['start_tick']
    return row

def review(bid):
    batch_path=SP/'batches'/f'{bid}.json';batch=read(batch_path)
    if any(not (SP/'records'/f'golf27_{c["id"]}.json').exists() for c in batch['cards']):return dict(state='awaiting_complete_batch')
    rows=[one(c) for c in batch['cards']];candidate=[r for r in rows if r['arm']=='B'];outcome=classify(candidate);d=discrimination(batch['plan']['discrimination'],{'cartesian_outcome':outcome});failures=[]
    for r in candidate:
        if r['first_fault']:failures.append(dict(id=r['card']+':joint',physics_step=r['first_fault']['physics_step'],kind='joint_limit:'+r['first_fault']['joint'],phase='measured',is_failure=True))
        if r['trial'] and r['trial']['palm_rise_m']>=.025 and r['trial']['object_max_rise_m']<.010:failures.append(dict(id=r['card']+':empty_lift',physics_step=3*r['trial']['post_frame']-1,kind='empty_trial_lift',phase='trial_lift',is_failure=True))
    entry=dict(batch=bid,complete_batch=True,arrivals=sum(r['arrived'] for r in candidate),changed_commands=sum(r['direct_command'] for r in candidate),first_failure=first_physical_failure(failures),joint_failure=any(r['first_fault'] is not None for r in candidate),discrimination=d,handoff=assess_handoff(None,None,False));history=[]
    for p in sorted((SP/'auto_history').glob('*.json')):
        h=read(p)
        if h['batch']>=bid or h['mechanism']!=batch['plan']['mechanism_key']:continue
        direct=SP/'preload_audits'/f'{h["batch"]}_review_v2.json';history.append(read(direct)['entry'] if direct.exists() else h['entry'])
    result=dict(batch=bid,batch_sha256=sha(batch_path),rows=rows,outcome=outcome,discrimination=d,entry=entry,decision=decide([*history,entry]),scope='direct approach audit; original batch review retained; no matched-state physical counterfactual')
    dest=SP/'cartesian_audits'/f'{bid}.json'
    if dest.exists() and read(dest)!=result:raise LabError('Immutable direct approach review drift')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import sys
    r=review(sys.argv[1]);print(r.get('outcome'),r.get('decision',r))
