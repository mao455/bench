"""Interrupt early thumb-driven pushing with measured finger enclosure."""
from pathlib import Path
import json,numpy as np
from tennis_base import Policy as Parent
from stereo_surface import StereoSurface
from vision import world
class Policy(Parent):
    def __init__(self,layout=None):
        self.golf_prior=json.loads(Path(__file__).with_name('golf_grip_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.golf_parent_decision=None;self.golf_phase='monitor';self.golf_age=0;self.golf_confirm=0;self.golf_plane=None;self.golf_surface=StereoSurface();self.golf_low=None;self.golf_seen_low=False;self.golf_arm=None;self.golf_thumb=None
    def event(self,event,**kw):
        if event=='golf_parent_proposal':self.golf_parent_decision=kw;return
        super().event(event,**kw)
    def act(self,obs):
        self.golf_parent_decision=None;action=super().act(obs)
        if self.golf_parent_decision is None or self.downstream_stopped:return action
        raw=action[0].astype(float);target=raw.copy();q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q);thumb='right_finger1_joint1';ti=self.layout.names.index(thumb);arm=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];thumb_names=[n for n in self.layout.groups['right_hand'] if n.startswith('right_finger1_')]
        if self.golf_plane is None:
            self.golf_surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
            if self.golf_surface.last_surface is not None:self.golf_plane=self.golf_surface.last_surface[-1].copy();self.event('golf_support_history',plane_world=self.golf_plane.tolist(),assumption='fixed table support from current RGB, not fresh object location')
        height=None
        if self.golf_plane is not None:
            W=world(P[:3,3]);height=float(W[2]-(self.golf_plane[0]*W[0]+self.golf_plane[1]*W[1]+self.golf_plane[2]));self.golf_low=height if self.golf_low is None else min(self.golf_low,height);self.golf_seen_low=self.golf_seen_low or height<.18
        deficit=float(self.last_target[ti]-obs.q[ti]);condition=height is not None and .025<height<.22 and self.last_target[ti]>.5 and deficit>.08
        if self.golf_phase=='monitor':
            if self.golf_seen_low and height is not None and height>max(.18,self.golf_low+.10):self.golf_phase='done';self.event('golf_first_low_cycle_ended',object_hold='unknown; joint motion alone is not capture evidence')
            else:
                self.golf_confirm=self.golf_confirm+1 if condition else 0
                self.event('golf_enclosure_condition',condition='conditions_met' if condition else 'boundary_uncertain' if height is None else 'current_method_conditions_not_met',thumb_previous_command_deficit_rad=deficit,palm_height_above_RGB_support_m=height,prediction='pause arm/blocked thumb and enclose with other fingers may stop unfavorable pushing; current contact may also be helpful, so earlier ability can be lost')
                if self.golf_confirm>=3:
                    self.golf_phase='cage';self.golf_age=0;self.golf_arm=self.last_target[arm].copy();self.golf_thumb={n:float(obs.q[self.layout.names.index(n)]) for n in thumb_names};self.event('golf_enclosure_started',parent_decision='ACT simultaneously advances arm and thumb before opposing fingers enclose',freedom='hold arm and measured thumb posture while other fingers form enclosure',tracking_deficit_is_contact_force=False)
        if self.golf_phase in ('cage','thumb_close'):
            self.golf_age+=1;target[arm]=self.golf_arm
            for n,goal in self.golf_prior['closed_hand'].items():
                i=self.layout.names.index(n)
                if self.golf_phase=='cage' and n in self.golf_thumb:goal=self.golf_thumb[n]
                target[i]=self.last_target[i]+np.clip(goal-self.last_target[i],-.08,.08)
            if self.golf_age==12:self.golf_phase='thumb_close';self.event('golf_enclosure_thumb_close',other_finger_hold='not proven; bounded sequencing intervention')
            if self.golf_age>=24:self.golf_phase='done';self.event('golf_enclosure_return_ACT',actor_was_queried_on_every_actual_observation=True,capture_status='unknown; independent object trajectory required')
            count=max(2,int(np.ceil(np.max(abs(target-obs.q))/.03))+1);bad=[]
            for u in np.linspace(0,1,count):
                bad=self.routes.geometry.check(dict(zip(self.layout.names,map(float,obs.q+u*(target-obs.q)))))['intersections']
                if bad:break
            if bad:target=raw;self.golf_phase='done';self.event('golf_enclosure_revoked',pairs=bad,reason='nominal self geometry counterexample; return to checked parent proposal')
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32);info=dict(self.golf_parent_decision);info.update(actor='ACT_with_measured_golf_enclosure',golf_phase=self.golf_phase,thumb_previous_command_deficit_rad=deficit,palm_height_above_RGB_support_m=height,correction_command_change_rad=float(np.max(abs(target-raw))),command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step,measured_step_rad=self.measured_step)
        super().event('decision',**info);return target[None,:]
