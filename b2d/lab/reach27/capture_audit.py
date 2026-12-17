"""Offline response chain for the RGB tennis capture intervention; no policy imports."""
import json,sys
import h5py,numpy as np,yaml
from b2d.lab.core import PROJECT,read,write,lines,sha
from .state import SP,LAB
from .geometry import events
from .handoff_diagnostic import centers

def response_chain(condition_ticks,command_ticks,z_m,window=100,threshold_m=.035):
    if z_m is None:return dict(reached='unknown',triggered='unknown',object_response='unknown',reason='measured object trajectory missing')
    if not condition_ticks:return dict(reached='not_reached',triggered=False,object_response='not_reached',first_condition_tick=None)
    t=int(condition_ticks[0]);z=np.asarray(z_m)
    if not 0<=t<len(z):return dict(reached='unknown',triggered=bool(command_ticks),object_response='unknown',reason='condition outside measured window')
    end=min(len(z),t+window+1);lift=z[t:end]-z[t];hit=np.flatnonzero(lift>=threshold_m)
    return dict(reached=True,triggered=bool(command_ticks),first_condition_tick=t,first_changed_command_tick=min(command_ticks) if command_ticks else None,object_response=bool(len(hit)),first_lift_tick=t+int(hit[0]) if len(hit) else None,max_lift_m=float(max(lift)),window_ticks=end-t-1,required_lift_m=threshold_m)

def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];out=[]
    cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());zone=next(z for stage in cfg['metrics']['stages'] for z in stage['success_condition']['conditions'] if z['type']=='object_in_container_zone' and z['object']=='obj_056_tennis_ball_3')
    baseR=np.array([[0,-1,0],[1,0,0],[0,0,1]]);translation=np.array([.5,-.43,.75])
    for ep in c['episodes']:
        ev=events(run,ep);conditions=[e for e in ev if e['skill_event'] in ('tennis_prospective_condition','tennis_skill_condition')];ct=[e['tick'] for e in conditions if e['condition']=='conditions_met'];dec=[e for e in ev if e['skill_event']=='decision'];changed=[e['tick'] for e in dec if e.get('correction_command_change_rad',0)>1e-5 or (e.get('actor')=='observed_tennis_skill' and e.get('command_delta_rad',0)>1e-5)];path=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
        with h5py.File(path) as f:
            ball=centers(f['objects/'+zone['object']+'/pose_world'][:],zone['object_center_offset']);q=f['robot/qpos'][:];cmd=f['action/commanded'][:]
        chain=response_chain(ct,changed,ball[:,2]);errors=[dict(tick=e['tick'],condition=e['condition'],error_m=float(np.linalg.norm(np.array(e['center_m'])-baseR.T@(ball[e['tick']]-translation)))) for e in conditions if 0<=e['tick']<len(ball) and e.get('center_m') is not None]
        arm=[names.index(n) for n in layout['groups']['left_arm']];start=min(changed) if changed else None;actual=None if start is None or start+1>=len(q) else float(np.max(abs(q[start+1:min(start+11,len(q)),arm]-q[start,arm])))
        result=next((r for r in lines(SP/'results.jsonl') if r['card_id']==cid),None);delivery=next((r for r in result['rows'] if r['episode']==ep),None) if result else None
        solver_flags=sum(e.get('solver_success') is True for e in dec);feedback=bool(any(e['skill_event'] in ('tennis_visual_hold_observed','tennis_trial_lift_observed') for e in ev));truth_lift=chain.get('object_response') is True
        judgment='not_reached' if chain['reached']=='not_reached' else 'unknown' if chain['reached']=='unknown' else 'command_not_changed' if not changed else 'capture_counterexample' if not truth_lift else 'object_response_only' if not delivery or delivery.get('retained_ordered_stages',0)<4 else 'full_delivery'
        out.append(dict(card=cid,episode=ep,run=run.name,candidate_hash=c['candidate_hash'],recording_sha256=sha(path),chain=chain,measured_left_arm_change_next10_rad=actual,skill_phases={phase:sum(e.get('skill_phase')==phase for e in dec) for phase in sorted({e['skill_phase'] for e in dec if 'skill_phase' in e})},measured_release_eligible_ticks=sum(e.get('skill_event')=='tennis_measured_release_gate' and e.get('eligible') is True for e in ev),command_difference_scope='against same-query ACT proposal for residual controller; nonzero issued commands under independent ownership otherwise',command_changed_ticks=len(changed),solver_success_ticks=solver_flags,visual_hold_reported=feedback,visual_hold_false_positive=feedback and not truth_lift,geometry_revocations=[e for e in ev if e['skill_event'] in ('tennis_correction_revoked','tennis_skill_geometry_rejected')],prospective_conditions=len(conditions),conditions_met=len(ct),conditions_error_over40mm=sum(r['error_m']>.04 for r in errors if r['condition']=='conditions_met'),condition_labels=errors,delivery=delivery,judgment=judgment,scope='independent raw sphere centers and measured q; no online truth, solver flag never substitutes for object response; full delivery remains original native/strict score'))
    write(SP/f'{cid}_capture_audit.json',out);return out
if __name__=='__main__':
    for row in audit(sys.argv[1]):print(json.dumps({k:v for k,v in row.items() if k not in ('condition_labels','geometry_revocations','delivery')},ensure_ascii=False))
