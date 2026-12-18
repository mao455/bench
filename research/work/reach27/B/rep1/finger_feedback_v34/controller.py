"""Give way to measured finger blockage before pushing the arm farther down."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from golf_base import Policy as Parent
from finger_feedback import FingerFeedback
from tracking_guard import select as tracking_select
from lateral_control import preserve_parent_other_joints
class Policy(Parent):
    def reset(self):super().reset();self.finger_feedback=FingerFeedback()
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or self.owned or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));g=self.routes.geometry;poses=g.poses(q);P=poses['right_palm_link'];low=min(float((vertices@poses[n][:3,:3].T+poses[n][:3,3])[:,2].min()) for n,(vertices,faces) in zip(g.names,g.meshes) if n.startswith(('right_finger','right_palm')))
        target=action[0].astype(float).copy();nominal=target.copy();commandP=self.robot.pose(dict(zip(self.layout.names,map(float,target))));hi=[self.layout.names.index(n) for n in self.layout.groups['right_hand']];ai=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];error=float(np.max(abs(np.asarray(obs.q)[hi]-self.last_target[hi])))
        evidence=self.finger_feedback.update(self.t-1,float(P[2,3]),low,float(commandP[2,3]),error);accepted=False;reason='parent_control'
        if evidence['active'] and evidence['goal_z_m']>commandP[2,3]+.0005:
            goal=commandP[:3,3].copy();goal[2]=evidence['goal_z_m'];seed=target[ai];lower=np.maximum(self.layout.lower[ai]+1e-5,self.last_target[ai]-.04);upper=np.minimum(self.layout.upper[ai]-1e-5,self.last_target[ai]+.04)
            def residual(x):
                trial=dict(zip(self.layout.names,map(float,target)));trial.update(zip(self.layout.groups['right_arm'],x));T=self.robot.pose(trial);return np.r_[T[:3,3]-goal,.1*Rotation.from_matrix(commandP[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
            fit=least_squares(residual,np.clip(seed,lower+1e-7,upper-1e-7),bounds=(lower,upper),max_nfev=12);proposal=target.copy();proposal[ai]=fit.x;checked,report=tracking_select(self.layout,g,np.asarray(obs.q),self.last_target,proposal);target,accepted=preserve_parent_other_joints(self.layout,nominal,checked);reason=report['selected'] if accepted else 'unload_rejected_keep_parent'
        self.event('finger_feedback_prospective',**evidence,actual_palm_z_m=float(P[2,3]),lowest_measured_link_z_m=low,parent_command_palm_z_m=float(commandP[2,3]),command_changed=bool(np.max(abs(target-nominal))>1e-7),accepted=accepted,selection=reason,prediction='remove further downward palm drive when fingertips stall and measured fingers lag; test actual excess and grasp continuation')
        return np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)[None,:]
