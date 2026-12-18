"""Transfer capture/transport/release ownership at the measured tennis approach."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from bridge_base import Policy as Base
from tennis_vision import multiview,wrist_ball
from stereo_surface import StereoSurface
from vision import world
from transport_progress import ProgressWatch
from timed_reference import TimedReference
from approach_motion import ApproachMotion
from capture_space import corridor
from capture_motion import CaptureMotion
from partner_activity import PartnerActivity
from approach_feasibility import plan as approach_plan
from box_belief import MaskedBox,BoxBelief
class Parent(Base):
    def __init__(self,layout=None):
        self.tennis_prior=json.loads(Path(__file__).with_name('tennis_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.actor_decision=None;self.owned=False;self.skill_phase='approach_monitor';self.skill_age=0;self.skill_confirm=0;self.tennis_C=None;self.tennis_origin=None;self.hold_local=None;self.skill_R=None;self.skill_goal=None;self.skill_ref=None;self.skill_open=None;self.skill_closed=None;self.skill_fixed=None;self.box_surface=MaskedBox();self.box_belief=BoxBelief();self.box_status={};self.box_unknown=0;self.skill_raise_xy=None;self.skill_box=None;self.skill_box_tick=None;self.skill_boxes=[];self.skill_arrived=0;self.last_measured=None;self.measured_step=None;self.skill_previous_palm=None;self.skill_still=0;self.transport_watch=ProgressWatch();self.timed_reference=TimedReference();self.approach_motion=ApproachMotion();self.preopen_last_hand=None;self.capture_motion=CaptureMotion();self.partner_activity=PartnerActivity();self.partner_parent_confirm=0
    def observe(self,obs):
        self.measured_step=None if self.last_measured is None else float(np.max(abs(obs.q-self.last_measured)));self.last_measured=obs.q.copy();super().observe(obs)
    def event(self,event,**kw):
        if event=='decision' and kw.get('actor')=='frozen_ACT':self.actor_decision=kw;return
        super().event(event,**kw)
    def locate(self,obs,q,anchor=None):
        reference=self.tennis_C if self.owned else anchor
        if not self.owned and anchor is None:return None
        d=multiview(obs,q,self.robot,self.calibration,reference)
        if d is None:
            cal=self.calibration['left'];T=self.robot.pose(q,'L_arm_wrist_3_link')@np.array(cal['mount']);d=wrist_ball(obs.rgb['cam_wrist_left'],T,np.array(cal['K']),np.array(cal['dist']),self.tennis_prior['radius_m'],reference)
        if d is not None and not self.owned and np.linalg.norm(d['center']-anchor)>.16:d=None
        if not self.owned:self.event('tennis_identity_condition',reference='current_proposed_left_hand_capture_region',anchor_m=anchor.tolist(),previous_center_m=None if self.tennis_C is None else self.tennis_C.tolist(),selected_center_m=None if d is None else d['center'].tolist(),condition='conditions_met' if d is not None else 'boundary_uncertain',prediction='current approach can replace an unrelated early color association; no identity assigned to distant green regions')
        if d is not None:self.tennis_C=d['center'].copy()
        return d
    def phase(self,p):
        self.event('tennis_skill_transition',from_phase=self.skill_phase,to_phase=p);self.skill_phase=p;self.skill_age=0;self.skill_confirm=0
    def act(self,obs):
        self.actor_decision=None
        if self.owned:return self.skill_act(obs)
        action=super().act(obs)
        if self.actor_decision is None or self.downstream_stopped:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');raw=action[0];T=self.robot.pose(dict(zip(self.layout.names,map(float,raw))),'left_palm_link');d=self.locate(obs,q,T[:3,:3]@np.array(self.tennis_prior['held_center_local_m'])+T[:3,3]);left=[self.layout.names.index(n) for n in self.layout.groups['left_hand'] if n.endswith('joint1')];right=[self.layout.names.index(n) for n in self.layout.groups['right_hand'] if n.endswith('joint1')];local=np.array(self.tennis_prior['held_center_local_m']);gap=None if d is None else float(np.linalg.norm(d['center']-(T[:3,:3]@local+T[:3,3])));ok=d is not None and .55<float(np.mean(raw[left]))<1.1 and float(np.mean(obs.q[right]))<.90
        right_arm=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];right_hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand']]
        partner=self.partner_activity.update(self.t-1,self.robot.pose(q)[:3,3],np.asarray(obs.q)[right_hand],float(np.max(abs(self.last_target[right_arm]-np.asarray(obs.q)[right_arm]))),float(np.max(abs(raw[right_arm]-self.last_target[right_arm]))))
        motion=self.approach_motion.update(self.t-1,None if d is None else d['center'],P)
        support_height=None;support_source=None
        if ok:
            self.box_surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
            if self.box_surface.last_surface is not None:
                plane=self.box_surface.last_surface[-1];W=world(d['center']);support_height=float(W[2]-(plane[0]*W[0]+plane[1]*W[1]+plane[2]))
            plane_ok=support_height is not None and -.015<support_height<self.tennis_prior['radius_m']+.025
            ok=plane_ok or motion['noncarried'];support_source='current_stereo_plane' if plane_ok else 'observed_noncarried_during_approach' if motion['noncarried'] else 'unknown_support'
        approach=None
        if ok:
            open_hand=dict(self.tennis_prior['open_hand']);open_hand['left_finger1_joint1']=float(self.layout.initial_target[self.layout.names.index('left_finger1_joint1')])
            # Preserve the admitted first400 decisions exactly. Later ownership
            # requires a compatible grasp approach before interrupting ACT.
            if self.t>400:
                planned_open=q.copy();planned_open.update(open_hand)
                space=corridor(self.routes.geometry,planned_open,d['center'],local,self.tennis_prior['radius_m'])
                ok=space['clear']
                self.event('tennis_prospective_capture_corridor',condition='conditions_met' if ok else 'current_method_conditions_not_met',nominal_full_open=space,prediction='a complete nominal capture corridor must be available before taking ownership; actual opening still requires measured confirmation',delivery_certified=False)
            if ok:
                approach=approach_plan(self.robot,self.routes.geometry,self.layout,obs.q,d['center'],P[:3,:3],local,open_hand,1190-(self.t-1));ok=approach['viable'];self.event('tennis_approach_feasibility',**approach)
        if self.t>400:
            self.partner_parent_confirm=self.partner_parent_confirm+1 if ok else 0
            deferred=bool(ok and not partner['eligible'])
            self.event('parent_activity_counterfactual',parent_capture_eligible=bool(ok),parent_would_handoff=self.partner_parent_confirm>=3,deferred=deferred,prediction='keep ACT partner transport active before taking both arms; activity is not proof of task completion',**partner)
            self.split_partner=partner
            self.event('split_ownership_condition',left_capture_eligible=bool(ok),right_busy=not partner['eligible'],prediction='left capture need not freeze right ACT; defer shared transport until measured partner activity settles')
        self.skill_confirm=self.skill_confirm+1 if ok else 0
        self.event('tennis_skill_condition',support_motion=motion,support_source=support_source,support_height_m=support_height,condition='conditions_met' if ok else 'boundary_uncertain' if d is None else 'current_method_conditions_not_met',gap_m=gap,center_m=None if d is None else d['center'].tolist(),prediction='measured alignment before closure and fresh-box delivery replace continued ACT capture/opening')
        if self.skill_confirm>=3:
            self.split_control_active=self.t>400 and not partner['eligible'];self.split_right=action[0].copy();self.split_ACT_unmasked=action[0].copy();self.split_idle=0
            self.owned=True;self.skill_R=P[:3,:3].copy();self.tennis_origin=d['center'].copy();self.skill_fixed=self.last_target.copy();self.skill_open=dict(self.tennis_prior['open_hand']);self.skill_open['left_finger1_joint1']=float(self.layout.initial_target[self.layout.names.index('left_finger1_joint1')]);self.skill_closed=dict(self.tennis_prior['closed_hand']);self.skill_goal=P[:3,3].copy();self.skill_ref=P[:3,3].copy();self.phase('preopen');self.event('tennis_action_owner_changed',from_actor='frozen_ACT',to_actor='observed_tennis_skill',right_hand_open_measured=True,remaining_ticks=1190-self.t);return self.skill_act(obs)
        super().event('decision',**self.actor_decision);return action
    def skill_act(self,obs):
        self.skill_age+=1;q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');d=self.locate(obs,q);C=None if d is None else d['center'];local=np.array(self.tennis_prior['held_center_local_m']);target=self.skill_fixed.copy();hand=self.skill_open if self.skill_phase in ('preopen','align','release','withdraw','finished') else self.skill_closed
        for n,v in hand.items():
            i=self.layout.names.index(n);target[i]=self.last_target[i]+np.clip(v-self.last_target[i],-.08,.08)
        if self.skill_phase=='preopen':
            hand_indices=[self.layout.names.index(n) for n in self.layout.groups['left_hand']];measured_hand=np.asarray(obs.q)[hand_indices]
            settled=self.preopen_last_hand is not None and np.max(abs(measured_hand-self.preopen_last_hand))<.02;self.preopen_last_hand=measured_hand.copy()
            actual_space=corridor(self.routes.geometry,q,C,local,self.tennis_prior['radius_m'])
            commanded_space=corridor(self.routes.geometry,dict(zip(self.layout.names,map(float,target))),C,local,self.tennis_prior['radius_m'])
            posture_error=max(abs(obs.q[self.layout.names.index(n)]-v) for n,v in self.skill_open.items())
            opened=settled and actual_space['clear'] and commanded_space['clear']
            self.event('tennis_preopen_geometric_gate',eligible=bool(opened),measured_fingers_settled=bool(settled),exact_posture_error_rad=float(posture_error),actual_corridor=actual_space,commanded_corridor=commanded_space,solver_status_used=False)
            self.skill_confirm=self.skill_confirm+1 if opened else 0
            if self.skill_confirm>=3:self.phase('align')
            elif self.skill_age>30:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='measured and commanded capture corridors not ready before approach; no blind advance')
        elif self.skill_phase=='align':
            if C is not None:self.skill_goal=C-self.skill_R@local
            aligned=C is not None and np.linalg.norm(P[:3,3]-self.skill_goal)<.008
            self.skill_confirm=self.skill_confirm+1 if aligned else 0
            if self.skill_confirm>=3:self.tennis_origin=C.copy();self.phase('close')
            elif self.skill_age>75:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='alignment did not converge; no repeated local retuning')
        elif self.skill_phase=='close':
            if self.skill_age>=24:self.skill_goal=P[:3,3]+[0,0,.07];self.phase('trial_lift')
        elif self.skill_phase=='trial_lift':
            relative=None if C is None else P[:3,:3].T@(C-P[:3,3]);held=C is not None and C[2]-self.tennis_origin[2]>.025 and np.linalg.norm(relative-local)<.04
            if self.t>400:
                evidence=self.capture_motion.update(self.t-1,C,P,self.tennis_origin)
                self.event('tennis_capture_motion_witness',fixed_prior_gate=bool(held),**evidence)
                held=held or evidence['eligible']
            self.skill_confirm=self.skill_confirm+1 if held else 0
            if self.skill_confirm>=3:self.hold_local=relative.copy();self.skill_raise_xy=P[:2,3].copy();self.phase('raise_clear');self.event('tennis_trial_lift_observed',sphere_lift_m=float(C[2]-self.tennis_origin[2]),local_center_m=relative.tolist())
            elif self.skill_age>35:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='actual visual trial lift failed; no automatic release or blind replay')
        if self.skill_phase in ('raise_clear','transport'):
            box,evidence=self.box_surface.box(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'],q,self.routes.geometry);self.box_belief.observe(box,self.t)
            if self.box_belief.center is not None:self.skill_box=self.box_belief.center.copy();self.skill_box_tick=self.box_belief.last_observed
            g=self.routes.geometry;poses=g.poses(q);low=min(float((poses[n][:3,:3]@g.centers[k]+poses[n][:3,3])[2]-abs(poses[n][2,:3])@g.half[k]) for k,n in enumerate(g.names) if n.startswith('left_'))
            hand_clear=self.skill_box is not None and low>self.skill_box[2]+.055
            self.box_status=self.box_belief.assess(self.t,hand_clear);usable=self.box_status['usable'];self.box_unknown=0 if usable else self.box_unknown+1
            self.event('tennis_box_observation',box_m=None if self.skill_box is None else self.skill_box.tolist(),minimum_hand_z_m=low,hand_clear=bool(hand_clear),**self.box_status)
            if usable:
                high_goal=self.skill_box-self.skill_R@self.hold_local;high_goal[2]=max(self.skill_box[2]+(P[2,3]-low)+.06,self.skill_box[2]-(self.skill_R@self.hold_local)[2]+self.tennis_prior['radius_m']+.04)
                if self.skill_phase=='raise_clear':
                    self.skill_goal=np.r_[self.skill_raise_xy,high_goal[2]];arrived=hand_clear and np.linalg.norm(P[:3,3]-self.skill_goal)<.015;self.skill_confirm=self.skill_confirm+1 if arrived else 0
                    if self.skill_confirm>=3:self.phase('transport')
                else:
                    self.skill_goal=high_goal
                    if not hand_clear:self.skill_raise_xy=P[:2,3].copy();self.phase('raise_clear')
            else:
                self.skill_goal=P[:3,3].copy();self.skill_ref=P[:3,3].copy()
                if self.box_unknown>=20:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='box evidence unavailable20ticks after validity rules; preserve possible held sphere and return to observer')
            still=self.skill_previous_palm is not None and np.linalg.norm(P[:3,3]-self.skill_previous_palm)<.002;self.skill_still=self.skill_still+1 if still else 0
            allowed=self.skill_phase=='transport' and usable and C is not None and np.linalg.norm(C[:2]-self.skill_box[:2])<.035 and C[2]>self.skill_box[2]+self.tennis_prior['radius_m']+.025 and np.linalg.norm(P[:3,3]-self.skill_goal)<.015 and self.skill_still>=3
            if self.skill_phase=='transport':self.skill_confirm=self.skill_confirm+1 if allowed else 0
            self.event('tennis_measured_release_gate',eligible=bool(allowed),sphere_m=None if C is None else C.tolist(),box_m=None if self.skill_box is None else self.skill_box.tolist(),fresh_box=self.box_status['fresh'],usable_box=usable,box_evidence=self.box_status,measured_goal_error_m=float(np.linalg.norm(P[:3,3]-self.skill_goal)),solver_status_used=False)
            if self.skill_phase=='transport' and self.skill_confirm>=3:self.phase('release')
        elif self.skill_phase=='release':
            opened=max(abs(obs.q[self.layout.names.index(n)]-v) for n,v in self.skill_open.items())<.12
            if opened and self.skill_age>=12:self.skill_goal=P[:3,3]+[0,0,.12];self.phase('withdraw')
        elif self.skill_phase=='withdraw':
            if np.linalg.norm(P[:3,3]-self.skill_goal)<.015:self.phase('finished')
        self.skill_previous_palm=P[:3,3].copy();fit=None;final_goal=self.skill_goal.copy()
        if self.skill_phase in ('raise_clear','transport'):
            progress=self.transport_watch.update(final_goal,P[:3,3],self.box_status.get('usable',False))
            self.event('tennis_transport_progress',**progress)
            if progress['stalled']:
                self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='20 measured intervals without2mm progress toward one stable goal; keep possible held object',error_m=progress['current_error_m'])
        if self.skill_phase in ('blocked','finished'):target=self.last_target.copy()
        else:
            if self.skill_phase in ('raise_clear','transport'):
                path_remaining=float(np.linalg.norm(final_goal-P[:3,3]))
                if self.skill_phase=='raise_clear' and self.skill_box is not None:
                    horizontal_goal=self.skill_box[:2]-(self.skill_R@self.hold_local)[:2];path_remaining+=float(np.linalg.norm(horizontal_goal-P[:2,3]))
                relative=None if C is None else P[:3,:3].T@(C-P[:3,3]);held=relative is not None and np.linalg.norm(relative-self.hold_local)<.04
                self.skill_ref,timing=self.timed_reference.advance(self.skill_ref,P[:3,3],final_goal,path_remaining,1190-(self.t-1),held and self.box_status.get('usable',False))
                self.event('tennis_transport_time_allocation',**timing)
            else:
                delta=final_goal-self.skill_ref;self.skill_ref+=delta*min(1.,.005/max(np.linalg.norm(delta),1e-9))
            arm=self.layout.groups['left_arm'];ai=[self.layout.names.index(n) for n in arm];seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(self.layout.upper[ai]-1e-5,seed+.04)
            def residual(x):
                trial=dict(zip(self.layout.names,map(float,target)));trial.update(zip(arm,x));pose=self.robot.pose(trial,'left_palm_link');return np.r_[pose[:3,3]-self.skill_ref,.1*Rotation.from_matrix(self.skill_R.T@pose[:3,:3]).as_rotvec(),.008*(x-seed)]
            fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=12);target[ai]=fit.x;bad=[];count=max(2,int(np.ceil(np.max(abs(target-obs.q))/.03))+1)
            for u in np.linspace(0,1,count):
                bad=self.routes.geometry.check(dict(zip(self.layout.names,map(float,obs.q+u*(target-obs.q)))))['intersections']
                if bad:break
            if bad:target=self.last_target.copy();self.phase('blocked');self.event('tennis_skill_geometry_rejected',pairs=bad)
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32);solved=self.robot.pose(dict(zip(self.layout.names,map(float,target))),'left_palm_link')
        self.event('decision',actor='observed_tennis_skill',skill_phase=self.skill_phase,box_observation_state=self.box_status,visible=C is not None,center=None if C is None else C.tolist(),box=None if self.skill_box is None else self.skill_box.tolist(),palm=self.robot.pose(q)[:3,3].tolist(),left_palm_m=P[:3,3].tolist(),goal=final_goal.tolist(),limited_reference_m=self.skill_ref.tolist(),solved_left_palm_m=solved[:3,3].tolist(),measured_goal_error_m=float(np.linalg.norm(P[:3,3]-final_goal)),solver_success=None if fit is None else bool(fit.success),solver_nfev=None if fit is None else fit.nfev,solver_exit=None if fit is None else fit.message,solver_residual_m=None if fit is None else float(np.linalg.norm(solved[:3,3]-self.skill_ref)),command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step,measured_step_rad=self.measured_step)
        return target[None,:]


from sphere_route import plan as sphere_plan,path_clear,drop_clear,release_allowed
from held_feedback import HeldFeedback
class Policy(Parent):
    def reset(self):
        super().reset();self.sphere_feedback=HeldFeedback();self.held_reference_pending=False;self.sphere_partner_target=None;self.sphere_route=None;self.sphere_waypoint=0;self.sphere_unknown=0;self.sphere_previous=None;self.sphere_still=0;self.sphere_replans=0
    def skill_act(self,obs):
        if self.t>400 and self.skill_phase in ('raise_clear','transport'):return self.sphere_transport(obs)
        return super().skill_act(obs)
    def sphere_transport(self,obs):
        self.skill_age+=1;q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');d=self.locate(obs,q);C=None if d is None else d['center'];target=self.last_target.copy();box,evidence=self.box_surface.box(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'],q,self.routes.geometry);self.box_belief.observe(box,self.t)
        if self.box_belief.center is not None:self.skill_box=self.box_belief.center.copy();self.skill_box_tick=self.box_belief.last_observed
        g=self.routes.geometry;ps=g.poses(q);low=min(float((v@ps[n][:3,:3].T+ps[n][:3,3])[:,2].min()) for n,(v,_) in zip(g.names,g.meshes) if n.startswith('left_'));clear=self.skill_box is not None and low>self.skill_box[2]+.055;self.box_status=self.box_belief.assess(self.t,clear)
        relative=None if C is None else P[:3,:3].T@(C-P[:3,3]);held=relative is not None and np.linalg.norm(relative-self.hold_local)<.04;usable=self.box_status['usable'];self.sphere_unknown=0 if held and usable else self.sphere_unknown+1
        self.event('sphere_transport_observation',held_relation=bool(held),sphere_m=None if C is None else C.tolist(),box_m=None if self.skill_box is None else self.skill_box.tolist(),box_evidence=self.box_status,minimum_hand_z_m=low)
        if self.sphere_unknown>=20:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='sphere transport lacked held/fresh-box evidence20ticks; preserve grasp')
        if self.skill_phase!='blocked' and held and usable:
            if self.sphere_route is not None and np.linalg.norm(self.skill_box-self.sphere_route['box'])>.02:
                self.sphere_replans+=1;self.sphere_route=None
                if self.sphere_replans>2:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='box changed repeatedly; finite replanning budget exhausted')
            if self.sphere_route is None and self.skill_phase!='blocked':
                self.sphere_route,report=sphere_plan(self.robot,g,self.layout,np.asarray(obs.q),self.last_target,self.hold_local,self.skill_box,self.tennis_prior['radius_m'],1190-(self.t-1),partner_joint_goal=self.sphere_partner_target);self.sphere_waypoint=0;self.event('sphere_route_prospective',**report)
                if self.sphere_route is None:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='no jointly checked partner/held-sphere route in finite search; task physical feasibility remains unknown')
            if self.sphere_route is not None and self.skill_phase!='blocked':
                arms=[self.layout.names.index(n) for group in ('right_arm','left_arm') for n in self.layout.groups[group]];way=self.sphere_route['waypoints'][self.sphere_waypoint];delta=way[arms]-self.last_target[arms];factor=min(1.,.04/max(float(np.max(abs(delta))),1e-12));tracking=float(np.max(abs(np.asarray(obs.q)[arms]-self.last_target[arms])));factor*=min(1.,.08/max(tracking,1e-12));target[arms]+=factor*delta
                valid,reason=path_clear(g,self.layout.names,np.asarray(obs.q),target,self.skill_box)
                if not valid:target=self.last_target.copy();self.phase('blocked');self.event('tennis_skill_geometry_rejected',reason=reason,pairs=reason.get('pairs',[]))
                arrived=float(np.max(abs(np.asarray(obs.q)[arms]-way[arms])))<.025
                if arrived and self.skill_phase!='blocked' and self.sphere_waypoint==0:self.sphere_waypoint=1;self.phase('transport')
                goal=self.sphere_route['sphere_goal'];still=self.sphere_previous is not None and np.linalg.norm(C-self.sphere_previous)<.002;self.sphere_still=self.sphere_still+1 if still else 0
                gap=None;drop=False
                if arrived and self.sphere_waypoint==1 and self.skill_phase!='blocked':drop,gap=drop_clear(g,self.layout.names,np.asarray(obs.q),C,np.r_[C[:2],self.skill_box[2]-.04],self.tennis_prior['radius_m'])
                eligible=release_allowed(C,goal,self.skill_box,self.tennis_prior['radius_m'],clear,self.sphere_still,drop,arrived,self.sphere_waypoint==1 and self.skill_phase!='blocked');self.skill_confirm=self.skill_confirm+1 if eligible else 0
                self.event('tennis_measured_release_gate',eligible=bool(eligible),sphere_m=C.tolist(),sphere_goal_m=goal.tolist(),box_m=self.skill_box.tolist(),actual_sphere_goal_error_m=float(np.linalg.norm(C-goal)),actual_drop_clear=drop,drop_blocking_link=gap,solver_status_used=False)
                if self.skill_confirm>=3:
                    self.skill_fixed=target.copy();self.skill_R=P[:3,:3].copy();self.skill_goal=P[:3,3].copy();self.skill_ref=P[:3,3].copy();self.phase('release')
                if not eligible and self.skill_phase=='transport':
                    settled=arrived and self.sphere_waypoint==1 and clear and drop and usable and self.box_status['fresh'] and self.measured_step is not None and self.measured_step<.002 and float(np.max(abs(target-self.last_target)))<1e-5
                    feedback=self.sphere_feedback.update(self.t-1,settled,relative,float(np.linalg.norm(C-goal)),self.hold_local)
                    self.event('held_reference_prospective',**feedback,settled=bool(settled),sphere_goal_error_m=float(np.linalg.norm(C-goal)),release_tolerance_m=.015,prediction='new observed held relation changes the route; release thresholds and checked drop are unchanged')
                    if feedback['replan']:
                        self.sphere_replans+=1
                        if self.sphere_replans>2:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='finite shared box/held-reference replanning budget exhausted')
                        else:
                            right=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];self.sphere_partner_target=self.sphere_route['waypoints'][-1][right].copy();old_local=self.hold_local.copy();self.hold_local=np.array(feedback['median_local_m']);self.sphere_route=None;self.skill_confirm=0;self.held_reference_pending=True
                            self.event('held_reference_choice_changed',old_local_m=old_local.tolist(),new_local_m=self.hold_local.tolist(),replans=self.sphere_replans,command_jump=False,partner='reuse checked existing joint goal; do not retreat another180mm')
                    elif feedback['revoke']:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='settled target still misses sphere goal, but no new stable bounded held relation; exit unchanged-command loop')

        if C is not None:self.sphere_previous=C.copy()
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32);goal=None if self.sphere_route is None else self.sphere_route['sphere_goal'].tolist();self.event('decision',actor='observed_tennis_skill',skill_phase=self.skill_phase,visible=C is not None,center=None if C is None else C.tolist(),box=None if self.skill_box is None else self.skill_box.tolist(),palm=self.robot.pose(q)[:3,3].tolist(),left_palm_m=P[:3,3].tolist(),goal=goal,goal_kind='held_sphere_center',command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step,sphere_waypoint=self.sphere_waypoint,solver_success=None)
        return target[None,:]


from split_control import indices as owned_indices,combine as combine_owners
SplitParent=Policy
class Policy(SplitParent):
    def reset(self):
        super().reset();self.split_control_active=False;self.split_right=None;self.split_ACT_unmasked=None;self.split_partner=None;self.split_idle=0;self.split_hold_unknown=0
    def act(self,obs):
        if self.owned and self.split_control_active:
            self.actor_decision=None
            self.split_right=Base.act(self,obs)[0].copy()
            q=dict(zip(self.layout.names,map(float,obs.q)));arm=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand']]
            self.split_partner=self.partner_activity.update(self.t-1,self.robot.pose(q)[:3,3],np.asarray(obs.q)[hand],float(np.max(abs(self.last_target[arm]-np.asarray(obs.q)[arm]))),float(np.max(abs(self.split_right[arm]-self.last_target[arm]))))
            self.split_idle=self.split_idle+1 if self.split_partner['eligible'] else 0
            return self.skill_act(obs)
        return super().act(obs)
    def skill_act(self,obs):
        if not self.split_control_active:return super().skill_act(obs)
        right=owned_indices(self.layout,'right');left=owned_indices(self.layout,'left');self.skill_fixed[right]=self.split_right[right]
        if self.skill_phase in ('raise_clear','transport'):
            if self.split_idle>=3:
                self.split_control_active=False;self.skill_fixed=self.last_target.copy();self.event('split_to_shared_transport',right_quiet_ticks=self.split_idle,earlier_stage_success_certified=False);return super().skill_act(obs)
            q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');d=self.locate(obs,q);held=d is not None and self.hold_local is not None and np.linalg.norm(P[:3,:3].T@(d['center']-P[:3,3])-self.hold_local)<.04
            self.split_hold_unknown=0 if held else self.split_hold_unknown+1
            if self.split_hold_unknown>=20:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='held sphere evidence absent20ticks while partner continues; no blind transport')
            skill=self.last_target.copy();self.event('split_transport_wait',actual_hold_observed=bool(held),right_quiet_ticks=self.split_idle,partner=self.split_partner,remaining_ticks=1190-self.t)
        else:skill=super().skill_act(obs)[0]
        target,report=combine_owners(self.layout,self.routes.geometry,np.asarray(obs.q),self.last_target,skill,self.split_right)
        if report['selected']!='combined_checked':self.phase('blocked')
        if report['halt']:self.downstream_stopped=True;self.split_control_active=False
        self.event('split_control_command',**report,right_ACT_step_rad=float(np.max(abs(target[right]-self.last_target[right]))),left_difference_from_ACT_rad=float(np.max(abs(target[left]-self.split_ACT_unmasked[left]))),command_changed=bool(np.max(abs(target[left]-self.split_ACT_unmasked[left]))>1e-7),right_retained=bool(np.array_equal(target[right],self.split_right[right])),left_phase=self.skill_phase)
        return np.asarray(target,np.float32)[None,:]
