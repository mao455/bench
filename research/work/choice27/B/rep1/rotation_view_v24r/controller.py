"""Compare stronger sphere identity with original and ACT capture ownership."""
import numpy as np
from identity_parent_controller import Policy as Parent
from identity_observer import DualPlane,serial
from identity_mode import MODE
from b2d.lab.choice27.active_view import BoxRecorder
from b2d.lab.choice27.identity_boundary import comparison
class Policy(Parent):
    def reset(self):
        super().reset();self.golf_observer=DualPlane(self,MODE);self.identity_sequence=0;self.stereo_box=BoxRecorder(self.stereo_box,self)
    def act(self,obs):
        tick=self.t-1;self.golf_observer.context(obs,tick)
        if tick>=400 and self.downstream and self.bridge_done and not self.owned and not self.downstream_stopped:
            P=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))));anchor=P[:3,:3]@self.golf_local+P[:3,3]
            old=self.golf_observer.original.memory.select(tick,anchor);new=self.golf_observer.shape_memory.select(tick,anchor)
            self.event('choice27_identity_prediction',sequence=self.identity_sequence,input_cutoff_tick=tick,before_divergent_action=True,method=MODE,
                old_selected=serial(old),shape_selected=serial(new),q_measured=np.asarray(obs.q).tolist(),previous_target=self.last_target.tolist(),anchor_m=anchor.tolist(),
                old_history=serial(self.golf_observer.original.memory.tracks),shape_history=serial(self.golf_observer.shape_memory.tracks),**comparison(old,new));self.identity_sequence+=1
        return super().act(obs)
