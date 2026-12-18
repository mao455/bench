"""Independent raw-input replay and first source-command attribution."""
import copy,hashlib,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .identity_cutoff import equivalent
from .post_view_wrist import ViewWrist


def original_command(policy,obs,state):
    from geometric_capture import Capture
    d=state['detector_selected'];d=None if d is None else dict(d,center=np.asarray(d['center']))
    policy.golf_observer=SimpleNamespace(plane=None if state['plane'] is None else np.asarray(state['plane']),memory=SimpleNamespace(select=lambda *args:d),update=lambda *args:d)
    cap=Capture(policy,obs)
    for name in ['R','local','goal']:setattr(cap,name,np.asarray(state[name]))
    cap.hand=dict(state['hand']);cap.C=np.asarray(state['center']);cap.Ctick=state['center_tick'];cap.phase=state['phase'];cap.age=state['age']-1;cap.total=state['total']-1;cap.view_arrived=state['view_arrived'];cap.view_deadline=state['view_deadline'];cap.view_box=state['view_box'];cap.view_history=list(state['view_history']);cap.view_tried=True;cap.yaw_decided=True;cap.integrator_announced=True
    # A new empty wrist track cannot have3distinct observations. Thus this
    # first source decision is replayed with original control ownership.
    return cap.step(obs)


def audit(cid):
    card=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/card['run_id'];ep=card['episodes'][0];ev=events(root,ep);forecasts=[e for e in ev if e['skill_event']=='choice27_post_view_wrist_prediction'];sources=list((root/'recordings').rglob('*.hdf5'))
    if not sources:return dict(card=cid,status='unknown_no_recording',predictions=0,failures=[],command=None)
    sys.path.insert(0,str(CANDIDATES/card['option']))
    from robot import Robot
    from routes import Routes
    layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{ep:06d}.json'));urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);prior=read(CANDIDATES/card['option']/'capture_prior.json')
    p=SimpleNamespace(robot=robot,routes=routes,layout=layout,calibration=read(CANDIDATES/card['option']/'calibration.json'),golf_local=np.asarray(prior['held_center_local_m']),act_queries=0,measured_step=0.,event=lambda *args,**kwargs:None)
    tracker=ViewWrist();bad=[];command=None
    with h5py.File(sources[0]) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    for sequence,e in enumerate(forecasts):
        tick=e['input_cutoff_tick'];p.t=tick+1;p.last_target=a[tick-1].copy();rgb={}
        if e['sequence']!=sequence or not e['before_divergent_action']:bad.append([tick,'sequence_or_late_prediction'])
        if e['names']!=list(layout.names) or not np.array_equal(e['q_measured'],q[tick]) or not np.array_equal(e['previous_target'],a[tick-1]):bad.append([tick,'actual_q_or_previous_command'])
        for name,d in e['raw_RGB'].items():
            frame=np.asarray(Image.open(root/'audit'/d['artifact']).convert('RGB'));rgb[name]=frame
            if hashlib.sha256(frame.tobytes()).hexdigest()!=d['sha256']:bad.append([tick,'raw_RGB_hash'])
        obs=Obs(q=q[tick],rgb=rgb,instruction='');before=copy.deepcopy(tracker);orig=e['original_selected'];state=e['capture_state'];result=tracker.update(p,obs,np.asarray(state['center']),e['support_z_m'],e['arrived_tick'],orig,e['phase'])
        if not equivalent(result,e):bad.append([tick,'raw_current_history_replay'])
        mutant=SimpleNamespace(q=q[tick].copy(),rgb=dict(rgb,future_frame=np.ones((1,1,3),np.uint8)),future_native=[999]*3,future_score=True)
        again=before.update(p,mutant,np.asarray(state['center']),e['support_z_m'],e['arrived_tick'],orig,e['phase'])
        if not equivalent(result,again):bad.append([tick,'future_dependence'])
        if result['eligible'] and command is None:
            parent=original_command(p,obs,state);delta=np.abs(parent-a[tick]);j=int(np.argmax(delta));command=dict(tick=tick,enabled=e['enabled'],max_same_input_command_difference_rad=float(delta[j]),joint=layout.names[j],original_target=parent.tolist(),actual_target=a[tick].tolist(),first_source_decision=True)
            if not e['enabled'] and delta[j]>1e-6:bad.append([tick,'shadow_changed_parent_command'])
    out=dict(card=cid,status='failed' if bad else 'verified' if forecasts else 'not_reached',predictions=len(forecasts),failures=bad,command=command,source_sha256=sha(sources[0]),scope='Exact current lossless wrists, measured named q and issued target, causal3-observation history, nominal robot exclusion and future mutation. First eligible source decision compared to original production Capture command. No counterfactual physical outcome inferred.')
    write(SP/f'{cid}_post_view_wrist_cutoff.json',out);return out

if __name__=='__main__':print(audit(sys.argv[1]))
