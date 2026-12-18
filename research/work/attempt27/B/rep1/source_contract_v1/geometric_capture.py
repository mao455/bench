"""Small-ball capture from RGB and named measured FK; no ACT proposal inputs."""
import time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from golf_plane import PlaneGolf
from b2d.lab.attempt27.source_contract import SourceContract
from golf_vision import ray_locate
from vision import world
from tracking_guard import checked
from b2d.lab.choice27.away_capture_boundary import plan as away_plan
from away_mode import ENABLED as AWAY_ENABLED
from yaw_rescue_mode import ENABLED as RESCUE_ENABLED
from b2d.lab.choice27.boundary_yaw_plan import plan as boundary_plan
from b2d.lab.choice27 import active_view
from active_view_mode import ENABLED as VIEW_ENABLED
from rotation_view_mode import ENABLED as ROTATION_VIEW_ENABLED
from b2d.lab.choice27.rotation_view import record as rotation_view_record
from post_view_wrist_mode import ENABLED as WRIST_ENABLED
from b2d.lab.choice27.post_view_wrist import ViewWrist,record as wrist_record
RADIUS=.021
ERROR_BAND_MM=15.

from b2d.lab.choice27.boundary import boundary
from b2d.lab.choice27.cavity_boundary import forecast

class Capture:
    def __init__(self,policy,obs):
        self.view_wrist=ViewWrist();self.wrist_permission=False;self.view_tried=False;self.view_arrived=None;self.view_history=[];self.view_deadline=None;self.view_box=None;self.yaw_decided=False;self.yaw_target=None;self.yaw_R=None;self.yaw_start=None;self.p=policy;self.start=policy.t-1;self.phase='preshape_observe';self.age=0;self.total=0;self.done=False;self.reason=None;self.detector=policy.golf_observer;self.C=None;self.Ctick=None;self.plane=None;self.center0=None;self.hold_history=[];self.held=False;self.integrator_announced=False;self.cavity_announced=False;self.cavity_correction_announced=False
        q=dict(zip(policy.layout.names,map(float,obs.q)));P=policy.robot.pose(q);self.R=P[:3,:3].copy();self.origin=P[:3,3].copy();forward=self.R[:2,2];forward=forward/max(np.linalg.norm(forward),1e-9);self.goal=self.origin.copy();self.fixed=policy.last_target.astype(float).copy();self.ref=self.origin.copy();self.local=None;self.hand={n:q[n] for n in policy.layout.groups['right_hand']}
        for i in range(2,6):self.hand[f'right_finger{i}_joint3']=.6;self.hand[f'right_finger{i}_joint4']=.5
        warm=policy.golf_observer.memory.select(policy.t-1,P[:3,:3]@policy.golf_local+P[:3,3])
        if warm is not None:self.C=np.asarray(warm['center']).copy();self.Ctick=int(warm['observed_tick'])
        self.contract=SourceContract(self.C,self.Ctick,'inherited_supported')
        self.plane=None if policy.golf_observer.plane is None else policy.golf_observer.plane.copy()
        self.original_actor_calls=policy.act_queries;self.entry_feature=boundary(policy.robot,policy.routes.geometry,q,policy.golf_local)
        policy.event('choice27_prediction',sequence=0,input_cutoff_tick=self.start,before_divergent_action=True,method='supported_capture_v14',**self.entry_feature)
        policy.event('choice27_owner_change',previous='ACT_right_approach',next='independent_geometric_capture',scope='all right joints; left holds last issued target',ACT_calls_during_segment=0)
    def transition(self,phase):self.p.event('choice27_capture_transition',previous=self.phase,next=phase);self.phase=phase;self.age=0
    def finish(self,reason):self.done=True;self.reason=reason;self.p.event('choice27_capture_exit',reason=reason,observed_held=bool(self.held),ACT_calls_during_segment=self.p.act_queries-self.original_actor_calls,remaining_ticks=1190-(self.p.t-1))
    def step(self,obs):
        p=self.p;tick=p.t-1;self.age+=1;self.total+=1;q=dict(zip(p.layout.names,map(float,obs.q)));P=p.robot.pose(q);g=p.routes.geometry;poses=g.poses(q)
        anchor=P[:3,:3]@p.golf_local+P[:3,3]
        d=self.detector.update(tick,obs.rgb,anchor)
        if self.detector.plane is not None:self.plane=self.detector.plane.copy()
        if self.phase=='trial_lift':
            alt=ray_locate(obs,q,p.robot,p.calibration,self.C)
            if alt is not None:d=alt
        if d is not None:
            continuity=self.contract.update(tick,d['center'],int(d.get('observed_tick',tick)),d.get('source','supported'))
            p.event('attempt27_source_contract',**continuity,observation_tick=int(d.get('observed_tick',tick)))
            if continuity['accepted']:
                self.C=np.asarray(d['center']).copy();self.Ctick=int(d.get('observed_tick',tick))
                if continuity['replan'] and self.local is not None and self.phase in ('align','descend'):
                    self.goal=self.C-self.R@self.local+[0,0,.07];self.transition('align')
            else:d=None
        fresh=self.C is not None and tick-self.Ctick<=10 and not self.contract.conflict
        low=min(float((v@poses[n][:3,:3].T+poses[n][:3,3])[:,2].min()) for n,(v,_) in zip(g.names,g.meshes) if n.startswith('right_finger'))
        surface=None
        if self.plane is not None:
            W=world(P[:3,3]);surface=float(self.plane[0]*W[0]+self.plane[1]*W[1]+self.plane[2]-.75)
        handidx=[p.layout.names.index(n) for n in self.hand];err=max(abs(q[n]-v) for n,v in self.hand.items())
        self.wrist_permission=False
        if self.view_arrived is not None and self.phase in ('view_observe','align','descend'):
            saved=dict(R=self.R.tolist(),local=self.local.tolist(),goal=self.goal.tolist(),hand=dict(self.hand),center=None if self.C is None else self.C.tolist(),center_tick=self.Ctick,phase=self.phase,age=self.age,total=self.total,plane=None if self.plane is None else self.plane.tolist(),detector_selected=None if d is None else dict(center=np.asarray(d['center']).tolist(),observed_tick=int(d.get('observed_tick',tick))),view_arrived=self.view_arrived,view_deadline=self.view_deadline,view_box=self.view_box,view_history=list(self.view_history))
            wp=wrist_record(p,obs,self.view_wrist,self.C,surface,self.view_arrived,d,self.phase,WRIST_ENABLED,saved)
            if WRIST_ENABLED and wp['eligible']:
                proposal=dict(wp['selected'],center=np.asarray(wp['selected']['center']))
                continuity=self.contract.update(tick,proposal['center'],proposal['observed_tick'],'wrist_history')
                p.event('attempt27_wrist_source_contract',**continuity)
                if continuity['accepted']:
                    d=proposal;self.C=d['center'].copy();self.Ctick=d['observed_tick'];fresh=tick-self.Ctick<=10;self.wrist_permission=True
                    if continuity['replan'] and self.local is not None:
                        self.goal=self.C-self.R@self.local+[0,0,.07];self.transition('align')
        if self.phase=='preshape_observe':
            if np.linalg.norm(P[:3,3]-self.goal)<.012 and err<.12:
                if fresh:
                    if not self.yaw_decided:
                        self.yaw_decided=True;search_started=time.monotonic();prediction=away_plan(p,obs,self.C,self.hand,220-self.total,checked)
                        rescue=boundary_plan(p,obs,self.C,self.hand,220-self.total,checked,prediction,25.-(time.monotonic()-search_started))
                        p.event('choice27_yaw_rescue_prediction',enabled=RESCUE_ENABLED,**rescue)
                        if RESCUE_ENABLED and rescue['selected'] is not None:
                            prediction=dict(prediction,selected=rescue['selected'],original_reason=prediction['reason'],reason='complete_path_at_original_projection_boundary')
                        p.event('choice27_away_prediction',enabled=AWAY_ENABLED,**prediction)
                        if AWAY_ENABLED and prediction['selected'] is not None:
                            selected=prediction['selected'];self.yaw_target=np.asarray(selected['rotation_target']);self.yaw_R=np.asarray(selected['R']);self.yaw_start=tick
                            p.event('choice27_away_trigger',input_cutoff_tick=tick,before_divergent_action=True,yaw_rad=selected['yaw_rad'],rotation_target=self.yaw_target.tolist(),measured_palm_matrix=P.tolist(),rotation_forecast_ticks=selected['rotation_ticks'])
                            self.transition('rotate_away')
                    if self.phase!='rotate_away':
                        a=poses['right_finger1_tip_link'][:3,3];b=poses['right_finger2_tip_link'][:3,3];self.local=P[:3,:3].T@((a+b)/2-P[:3,3]);self.goal=self.C-self.R@self.local+[0,0,.07];self.transition('align')
                elif self.age>=55:self.finish('no_recent_supported_sphere_during_measured_pose_preshape')
        elif self.phase=='align':
            if fresh:self.goal=self.C-self.R@self.local+[0,0,.07];self.contract.bind()
            if np.linalg.norm(P[:3,3]-self.goal)<.01 and fresh:self.goal=self.C-self.R@self.local;self.transition('descend')
            elif self.C is not None and not fresh and np.linalg.norm(P[:3,3]-self.goal)<.01 and not self.view_tried:
                self.view_tried=True;prediction=active_view.plan(p,obs,self.C,surface,checked)
                p.event('choice27_active_view_prediction',sequence=0,enabled=VIEW_ENABLED,model_observed_tick=self.Ctick,phase_age=self.age,total_age=self.total,capture_state=dict(R=self.R.tolist(),local=self.local.tolist(),goal=self.goal.tolist(),hand=dict(self.hand),center=self.C.tolist(),center_tick=self.Ctick,phase=self.phase,age=self.age,total=self.total,plane=None if self.plane is None else self.plane.tolist(),detector_selected=None if d is None else dict(center=np.asarray(d['center']).tolist(),observed_tick=int(d.get('observed_tick',tick)))),**prediction)
                if VIEW_ENABLED:
                    if prediction['selected'] is None:self.finish('no_model_clear_active_view_handoff')
                    else:
                        self.view_deadline=tick+(90-self.age);self.view_box=prediction['box_envelope'];self.goal=np.asarray(prediction['selected']['goal_m']);self.view_history=[]
                        self.hand={n:float(p.last_target[p.layout.names.index(n)]) for n in self.hand}
                        p.event('choice27_active_view_trigger',input_cutoff_tick=tick,before_divergent_action=True,goal_m=self.goal.tolist(),original_align_deadline_tick=self.view_deadline)
                        self.transition('view_move')
        elif self.phase=='view_move':
            if np.linalg.norm(P[:3,3]-self.goal)<.005:
                self.view_arrived=tick;self.transition('view_observe')
                p.event('choice27_active_view_arrived',input_cutoff_tick=tick,palm_m=P[:3,3].tolist(),model_visibility=active_view.visibility(g,poses,self.C))
        elif self.phase=='view_observe':
            wrist=[] if d is None else active_view.wrist_observations(p,obs,np.asarray(d['center']),surface)
            self.view_history,check=active_view.confirm(self.view_history,d,tick,self.view_arrived,wrist)
            p.event('choice27_active_view_observation',input_cutoff_tick=tick,before_divergent_action=True,arrived_tick=self.view_arrived,q_measured=np.asarray(obs.q).tolist(),previous_target=p.last_target.tolist(),support_z_m=surface,observation=None if d is None else dict(center=np.asarray(d['center']).tolist(),observed_tick=int(d.get('observed_tick',tick))),history=self.view_history,wrist_observations=wrist,raw_RGB=active_view.raw_artifacts(obs.rgb,tick),**check)
            if check['accepted'] or self.wrist_permission:
                self.goal=self.C-self.R@self.local+[0,0,.07];self.transition('align');self.age=90-(self.view_deadline-tick)
                p.event('choice27_active_view_reacquired',input_cutoff_tick=tick,current_center_m=self.C.tolist(),source_tick=self.Ctick,observation_source='independent_current_wrist_history' if self.wrist_permission else 'original_supported_plus_current_wrist')
            elif tick-self.view_arrived>=15:self.finish('active_view_current_observation_unconfirmed_handoff')
        elif self.phase=='descend':
            if fresh:self.goal=self.C-self.R@self.local;self.contract.bind()
            if surface is not None:
                self.goal[2]=max(self.goal[2],surface+(P[2,3]-low)+.005)
            if np.linalg.norm(P[:3,3]-self.goal)<.008:
                admission=self.contract.check(tick,1190-tick)
                p.event('attempt27_close_contract',**admission,extra_ACT_calls=0)
                if not admission['allow']:
                    self.contract.wait+=1
                    if self.contract.wait>=10:self.finish('closure_observation_contract_timeout')
                    valid,bad,_=checked(g,p.layout.names,np.asarray(obs.q),p.last_target)
                    if not valid:self.finish('closure_wait_original_path_rejected')
                    return p.last_target.astype(float).copy()
                self.contract.wait=0
                self.center0=None if self.C is None else self.C.copy();self.goal=P[:3,3].copy()
                for i in range(1,6):
                    n=f'right_finger{i}_joint1';j=p.layout.names.index(n);self.hand[n]=min(p.layout.upper[j]-.05,max(q[n],self.hand[n])+.22)
                self.transition('close')
        elif self.phase=='close':
            if self.age>=20:self.lift_origin=P[:3,3].copy();self.goal=P[:3,3]+[0,0,.06];self.transition('trial_lift')
        elif self.phase=='trial_lift':
            if fresh and self.center0 is not None:
                local=P[:3,:3].T@(self.C-P[:3,3]);self.hold_history.append(local);self.hold_history=self.hold_history[-10:]
                self.held=len(self.hold_history)==10 and self.C[2]-self.center0[2]>.03 and np.max(np.linalg.norm(np.array(self.hold_history)-np.mean(self.hold_history,axis=0),axis=1))<.015
            if self.held:self.finish('observed_capture_handoff')
            elif self.age>=40:self.finish('trial_lift_unconfirmed_handoff_to_parent')
        if self.phase=='rotate_away':
            ai=[p.layout.names.index(n) for n in p.layout.groups['right_arm']]
            if np.max(abs(np.asarray(obs.q)[ai]-self.yaw_target[ai]))<.008:
                self.R=self.yaw_R.copy()
                a=poses['right_finger1_tip_link'][:3,3];b=poses['right_finger2_tip_link'][:3,3];self.local=P[:3,:3].T@((a+b)/2-P[:3,3])
                if fresh:self.goal=self.C-self.R@self.local+[0,0,.07];self.contract.bind();self.transition('align')
                else:
                    prediction=rotation_view_record(self,obs,surface,d,ROTATION_VIEW_ENABLED)
                    if ROTATION_VIEW_ENABLED and not self.view_tried and prediction['selected'] is not None:
                        self.view_tried=True;self.view_deadline=tick+90;self.view_box=prediction['box_envelope'];self.goal=np.asarray(prediction['selected']['goal_m']);self.view_history=[]
                        self.hand={n:float(p.last_target[p.layout.names.index(n)]) for n in self.hand}
                        p.event('choice27_rotation_view_trigger',input_cutoff_tick=tick,before_divergent_action=True,goal_m=self.goal.tolist(),original_align_deadline_tick=self.view_deadline)
                        self.transition('view_move')
                    else:self.finish('sphere_observation_expired_after_rotation')
                p.event('choice27_away_arrived',input_cutoff_tick=tick,measured_joint_error_rad=float(np.max(abs(np.asarray(obs.q)[ai]-self.yaw_target[ai]))),elapsed_ticks=tick-self.yaw_start)
        if self.total>=220 or self.age>=90 or (self.view_deadline is not None and self.phase in ('view_move','view_observe') and tick>=self.view_deadline):self.finish('finite_segment_budget_handoff')
        target=p.last_target.astype(float).copy()
        for n,v in self.hand.items():
            i=p.layout.names.index(n);target[i]+=np.clip(v-target[i],-.06,.06)
        if self.done:return p.last_target.astype(float).copy()
        if self.phase=='rotate_away':
            ai=[p.layout.names.index(n) for n in p.layout.groups['right_arm']]
            delta=self.yaw_target[ai]-p.last_target[ai];target[ai]=p.last_target[ai]+delta*min(1.,.04/max(1e-9,float(np.max(abs(delta)))))
            tracking=float(np.max(abs(target[ai]-np.asarray(obs.q)[ai])));valid,bad,samples=checked(g,p.layout.names,np.asarray(obs.q),target)
            if tracking>.08 or not valid:
                self.finish('away_rotation_tracking_or_path_rejected');target=p.last_target.astype(float).copy()
            p.event('choice27_away_command',input_cutoff_tick=tick,target=target.tolist(),q_measured=np.asarray(obs.q).tolist(),previous_target=p.last_target.tolist(),tracking_rad=tracking,path_valid=valid,path_samples=samples,blocking_pairs=bad,ACT_calls=p.act_queries-self.original_actor_calls)
            p.event('choice27_independent_command',phase=self.phase,palm_m=P[:3,3].tolist(),goal_m=self.goal.tolist(),sphere_m=None if self.C is None else self.C.tolist(),observation_age_ticks=None if self.Ctick is None else tick-self.Ctick,support_z_m=surface,minimum_finger_z_m=low,tracking_rad=err,command_delta_rad=float(np.max(abs(target-p.last_target))),path_valid=valid,path_samples=samples,ACT_calls=0)
            return target
        arm=p.layout.groups['right_arm'];ai=[p.layout.names.index(n) for n in arm];seed=target[ai].copy();lo=np.maximum(p.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,seed+.04)
        if self.phase in ('align','descend') and not self.integrator_announced:
            self.integrator_announced=True
            p.event('choice27_reference_integrator_enabled',input_cutoff_tick=tick,before_divergent_action=True,prediction='reach align/descend phase tolerance within90ticks unless tracking/path guard rejects',reference_origin='last issued FK',goal_m=self.goal.tolist(),measured_palm_m=P[:3,3].tolist())
        if self.phase=='close' and not self.cavity_announced:
            self.cavity_announced=True
            p.event('choice27_cavity_prediction',input_cutoff_tick=tick,before_divergent_action=True,**forecast(p.robot,p.layout.names,obs.q,self.hand,self.center0))
        if self.phase=='close' and self.center0 is not None:
            planned=dict(zip(p.layout.names,map(float,target)));Tp=p.robot.pose(planned)
            middle=(p.robot.pose(planned,'right_finger1_tip_link')[:3,3]+p.robot.pose(planned,'right_finger2_tip_link')[:3,3])/2
            local=Tp[:3,:3].T@(middle-Tp[:3,3]);self.goal=self.center0-self.R@local
            if not self.cavity_correction_announced:
                self.cavity_correction_announced=True
                p.event('choice27_cavity_correction_enabled',input_cutoff_tick=tick,before_divergent_action=True,goal_m=self.goal.tolist(),stored_observed_center_m=self.center0.tolist(),target_hand_midpoint_local_m=local.tolist())
        issued=p.robot.pose(dict(zip(p.layout.names,map(float,p.last_target))))
        reference_origin=issued[:3,3] if self.phase in ('align','descend','close','view_move','view_observe') else P[:3,3]
        delta=self.goal-reference_origin;ref=reference_origin+delta*min(1.,.005/max(np.linalg.norm(delta),1e-9))
        def residual(x):
            trial=dict(zip(p.layout.names,map(float,target)));trial.update(zip(arm,x));T=p.robot.pose(trial);return np.r_[T[:3,3]-ref,.12*Rotation.from_matrix(self.R.T@T[:3,:3]).as_rotvec(),.002*(x-seed)]
        fit=least_squares(residual,np.maximum(lo+1e-7,np.minimum(hi-1e-7,seed)),bounds=(lo,hi),max_nfev=20);target[ai]=fit.x
        if max(abs(target[ai]-np.asarray(obs.q)[ai]))>.08:
            self.finish('arm_tracking_requires_parent_recovery');target=p.last_target.astype(float).copy()
        valid,bad,samples=checked(g,p.layout.names,np.asarray(obs.q),target)
        if not valid:self.finish('nominal_path_rejected');target=p.last_target.astype(float).copy()
        if surface is not None and self.phase in ('align','descend','close'):
            tp=g.poses(dict(zip(p.layout.names,map(float,target))));tlow=min(float((v@tp[n][:3,:3].T+tp[n][:3,3])[:,2].min()) for n,(v,_) in zip(g.names,g.meshes) if n.startswith('right_finger'))
            if tlow<surface+.002 and tlow<low-.0001:
                target=p.last_target.astype(float).copy() if self.phase=='close' else target;target[ai]=p.last_target[ai];p.event('choice27_floor_descent_rejected',measured_low_m=low,target_low_m=tlow,support_m=surface)
        if self.phase in ('view_move','view_observe') and not self.done:
            env=active_view.environment_path(g,p.layout.names,np.asarray(obs.q),target,self.view_box,surface)
            if not env['clear']:self.finish('active_view_environment_path_rejected');target=p.last_target.astype(float).copy()
            p.event('choice27_active_view_command',input_cutoff_tick=tick,target=target.tolist(),previous_target=p.last_target.tolist(),q_measured=np.asarray(obs.q).tolist(),phase=self.phase,environment=env)
        p.event('choice27_independent_command',phase=self.phase,palm_m=P[:3,3].tolist(),goal_m=self.goal.tolist(),sphere_m=None if self.C is None else self.C.tolist(),observation_age_ticks=None if self.Ctick is None else tick-self.Ctick,support_z_m=surface,minimum_finger_z_m=low,tracking_rad=err,command_delta_rad=float(np.max(abs(target-p.last_target))),path_valid=valid,path_samples=samples,ACT_calls=0)
        p.event('decision',actor='choice27_independent_capture',visible=fresh,center=None if self.C is None else self.C.tolist(),box=None,palm=P[:3,3].tolist(),goal=self.goal.tolist(),command_delta_rad=float(np.max(abs(target-p.last_target))),actual_delta_rad=p.measured_step)
        return target
