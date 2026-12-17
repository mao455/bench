"""Preserve admitted first400; prepare a compatible empty-hand pose through a checked path."""
from pathlib import Path
import json,numpy as np
from handoff_base import Policy as Base
from bridge import Bridge
class Policy(Base):
    def __init__(self,layout=None):
        self.bridge_prior=json.loads(Path(__file__).with_name('post_delivery_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.bridge_guard=None;self.bridge_waypoints=None;self.bridge_index=0;self.bridge_done=False;self.bridge_failed=False;self.previous_measured_q=None;self.measured_step_rad=None
    def observe(self,obs):
        self.measured_step_rad=None if self.previous_measured_q is None else float(np.max(abs(obs.q-self.previous_measured_q)))
        self.previous_measured_q=obs.q.copy();super().observe(obs)
    def event(self,event,**kw):
        if event=='decision':
            kw['measured_step_rad']=self.measured_step_rad
            kw['command_step_rad']=kw.get('command_delta_rad',kw.get('actual_delta_rad'))
            kw['actual_delta_legacy_alias']='command_step_rad; use measured_step_rad for observed motion'

        if event=='handoff_to_ACT':
            event='prepare_ACT_handoff';kw.pop('first_ACT_action_tick',None);kw['ACT_deferred_until_measured_bridge_arrival']=True
        super().event(event,**kw)
    def act(self,obs):
        if not self.downstream or self.bridge_done:return super().act(obs)
        if self.bridge_guard is None:
            self.mode='handoff_bridge';self.branch=dict(kind='empty_hand_handoff',tick=self.t-1)
            self.bridge_guard=Bridge(self.routes,self.layout,self.B,self.bridge_prior);self.bridge_waypoints,report=self.bridge_guard.plan(obs.q)
            self.event('bridge_prospective_condition',condition='conditions_met' if report['success'] else 'current_method_conditions_not_met',prediction='empty-hand continuous bridge limits early ACT box displacement and enables later delivery',report=report)
            if self.bridge_waypoints is None:self.bridge_failed=True;self.mode='handoff_unavailable'
        target=self.last_target.copy();q=dict(zip(self.layout.names,map(float,obs.q)))
        if not self.bridge_failed:
            goal=self.bridge_waypoints[self.bridge_index];delta=goal-self.last_target;limit=np.full(len(delta),.08)
            for group in ('right_arm','left_arm'):
                for name in self.layout.groups[group]:limit[self.layout.names.index(name)]=.04
            factor=min(1.,float(np.min(limit/np.maximum(abs(delta),1e-12))));proposal=self.last_target+factor*delta
            clear=all(self.bridge_guard.clear(obs.q+u*(proposal-obs.q))[0] for u in (.5,1.))
            if clear:target=proposal
            else:self.bridge_failed=True;self.mode='handoff_unavailable';self.event('bridge_actual_state_rejected',reason='proposed increment no longer meets nominal self/box clearance; keep progress')
            if np.max(abs(np.asarray(obs.q)-goal))<.02:
                self.bridge_index+=1
                if self.bridge_index==len(self.bridge_waypoints):self.bridge_done=True;self.mode='act_downstream';self.event('bridge_measured_arrival',next_ACT_action_tick=self.t,remaining_policy_ticks=1190-self.t)
        self.event('decision',visible=False,center=None,box=self.B.tolist(),palm=self.robot.pose(q)[:3,3].tolist(),goal=None,actual_delta_rad=float(np.max(abs(target-self.last_target))),command_delta_rad=float(np.max(abs(target-self.last_target))),actor='empty_hand_bridge',bridge_waypoint=self.bridge_index)
        return self.layout.pack(self.layout.unpack(np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)))[None,:]
