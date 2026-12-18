"""Change first later-ball contact order while preserving parent arm targets."""
import numpy as np
from feedback_base import Policy as Parent
from thumb_sequence import ThumbSequence
from tracking_guard import checked
from vision import world
class Policy(Parent):
    def reset(self):super().reset();self.thumb_sequence=ThumbSequence()
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or self.owned or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q);plane=self.golf_observer.plane;height=None
        if plane is not None:
            W=world(P[:3,3]);height=float(W[2]-(plane[0]*W[0]+plane[1]*W[1]+plane[2]))
        others=[self.layout.names.index(f'right_finger{i}_joint1') for i in range(2,6)];closed=float(np.mean(np.asarray(obs.q)[others]))>1.10
        evidence=self.thumb_sequence.update(height,closed,self.golf_done);target=action[0].copy();nominal=target.copy();thumb=self.layout.names.index('right_finger1_joint1');accepted=False;reason='parent_control'
        if evidence['delay']:
            target[thumb]=self.last_target[thumb]+np.clip(self.layout.initial_target[thumb]-self.last_target[thumb],-.08,.08)
            valid,pairs,n=checked(self.routes.geometry,self.layout.names,np.asarray(obs.q),target)
            if valid:accepted=True;reason='checked_thumb_delay'
            else:target=nominal;reason='delay_path_rejected_keep_checked_parent'
        changed=bool(np.max(abs(target-nominal))>1e-7)
        self.event('golf_thumb_sequence_prospective',**evidence,command_changed=changed,accepted=accepted,selection=reason,parent_other_joints_unchanged=bool(np.array_equal(np.delete(target,thumb),np.delete(nominal,thumb))),actual_opposing_proximal_mean_rad=float(np.mean(np.asarray(obs.q)[others])),support_palm_height_m=height,thumb_command_rad=float(target[thumb]),parent_thumb_command_rad=float(nominal[thumb]),command_step_rad=float(abs(target[thumb]-self.last_target[thumb])),assumption='contact-order hypothesis, no online contact or sphere truth; ordinary ACT grasp may be lost')
        return np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)[None,:]
