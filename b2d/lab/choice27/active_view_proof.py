"""Actual selected capture branch on archived legal state; no simulation claims."""
import io,os,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash
from . import active_view


def run(method,cid):
    directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
    from geometric_capture import Capture
    from robot import Robot
    from routes import Routes
    from stereo_surface import StereoSurface
    from tracking_guard import checked
    card=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/card['run_id'];ev=events(root,card['episodes'][0]);source=next((root/'recordings').rglob('*.hdf5'))
    commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'}
    observations=read(SP/f'{cid}_align_observation_probe.json')['rows']
    matched=next((x for x in observations if x['measured_goal_error_mm']<10 and not x['fresh']),None)
    if matched is None:
        matched=next(x for x in observations if x['fresh']);normal=True
    else:normal=False
    tick=matched['tick'];current=commands[tick];previous=commands[tick-1]
    start=next(e['tick'] for e in ev if e['skill_event']=='choice27_supported_takeover')
    align=next(e['tick'] for e in ev if e['skill_event']=='choice27_capture_transition' and e['next']=='align')
    anchor=next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis')
    layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{card["episodes"][0]:06d}.json'))
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);g=routes.geometry;prior=read(directory/'capture_prior.json');logs=[]
    with h5py.File(source) as f:
        old=dict(center=np.asarray(current['sphere_m']),observed_tick=tick-current['observation_age_ticks'])
        detector=SimpleNamespace(plane=np.array([0.,0.,current['support_z_m']+.75]),memory=SimpleNamespace(select=lambda *args:old),update=lambda *args:old)
        p=SimpleNamespace(robot=robot,routes=routes,layout=layout,t=start+1,last_target=f['action/commanded'][start-1].copy(),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),calibration=read(directory/'calibration.json'),act_queries=0,measured_step=0.,event=lambda event,**kw:logs.append(dict(skill_event=event,**kw)),box_anchor=np.asarray(anchor['center']))
        p.stereo_box=active_view.BoxRecorder(StereoSurface(),p)
        for stamp in range(max(1,anchor['tick']-2),anchor['tick']+1):
            p.t=stamp+1
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][stamp],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']}
            p.stereo_box.box(rgb['cam_stereo_left'],rgb['cam_stereo_right'])
        p.t=start+1;cap=Capture(p,Obs(q=f['robot/qpos'][start],rgb={},instruction=''))
        named=dict(zip(layout.names,map(float,f['robot/qpos'][align])));P=robot.pose(named);poses=g.poses(named);middle=(poses['right_finger1_tip_link'][:3,3]+poses['right_finger2_tip_link'][:3,3])/2
        cap.local=P[:3,:3].T@(middle-P[:3,3]);cap.phase='align';cap.age=tick-align;cap.total=tick-start;cap.yaw_decided=True;cap.integrator_announced=True;cap.goal=np.asarray(previous['goal_m']);cap.C=np.asarray(previous['sphere_m']);cap.Ctick=tick-1-previous['observation_age_ticks']
        p.t=tick+1;p.last_target=f['action/commanded'][tick-1].copy();q=f['robot/qpos'][tick].astype(float);live=f['action/commanded'][tick].copy();initial=q.copy();initial_last=p.last_target.copy()
        rows=[]
        for i in range(1 if normal or method=='issued_gate_v16u' else 80):
            # Ideal actuator plus blank future frames is a negative observation fixture,
            # not reconstructed counterfactual physics or changed-view camera evidence.
            obs=Obs(q=q,rgb={cam:np.zeros((480,640,3),np.uint8) for cam in ['cam_overhead','cam_wrist_left','cam_wrist_right']},instruction='')
            target=cap.step(obs)
            rows.append(dict(tick=p.t-1,phase=cap.phase,target=target.tolist(),palm_m=robot.pose(dict(zip(layout.names,map(float,target))))[:3,3].tolist(),done=cap.done,reason=cap.reason))
            if cap.done:break
            q=target.copy();p.last_target=target.astype(np.float32);p.t+=1
        predictions=[e for e in logs if e['skill_event']=='choice27_active_view_prediction']
        cutoff_verified=False
        if predictions:
            e=predictions[0];p.t=tick+1;p.last_target=initial_last
            obs=Obs(q=initial,rgb={},instruction='')
            replay=active_view.plan(p,obs,np.asarray(e['center_m']),e['support_z_m'],checked)
            # Full input-cutoff replay; arbitrary future native/score fields are unused.
            obs=SimpleNamespace(q=initial.copy(),rgb={'future_frame':np.full((1,1,3),255)},future_score=999,future_native_center=[999]*3)
            mutated=active_view.plan(p,obs,np.asarray(e['center_m']),e['support_z_m'],checked)
            from .identity_cutoff import equivalent
            assert equivalent(replay,e) and replay==mutated
            cutoff_verified=True
        out=dict(method=method,card=cid,tick=tick,normal_path=normal,candidate_hash=candidate_hash(directory),first_command_error_to_live_rad=float(np.max(abs(np.asarray(rows[0]['target'])-live))),prediction_count=len(predictions),selected=bool(predictions and predictions[0]['selected']),cutoff_verified=cutoff_verified,rows=rows,events=logs,source_sha256=sha(source),ACT_calls=0,scope='Actual Capture.step from reconstructed recorded legal state. First command compared to live parent. After that q=target and blank future RGB are explicit numerical fixtures, not actual physical response or camera reacquisition. No native labels used online.')
        write(SP/f'{method}_{cid}_active_view_proof.json',out)
        print(method,cid,'normal',normal,'live_delta',out['first_command_error_to_live_rad'],'selected',out['selected'],'last',rows[-1]['phase'],rows[-1]['reason'],'ticks',len(rows),flush=True)


if __name__=='__main__':run(*sys.argv[1:3])
