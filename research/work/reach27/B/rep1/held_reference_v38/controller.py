"""Apply measured finger-blockage feedback to either active ACT hand."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from golf_base import Policy as Parent
from finger_feedback import FingerFeedback
from tracking_guard import select as tracking_select
from bilateral_selection import arm_only
class Policy(Parent):
    def reset(self):super().reset();self.feedback_states={side:FingerFeedback() for side in ('right','left')}
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or (self.owned and not self.split_control_active) or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));g=self.routes.geometry;poses=g.poses(q);nominal=action[0].astype(float).copy();proposals={};records=[]
        for side in (('right',) if self.split_control_active else ('right','left')):
            link=side+'_palm_link';P=poses[link];low=min(float((v@poses[n][:3,:3].T+poses[n][:3,3])[:,2].min()) for n,(v,f) in zip(g.names,g.meshes) if n.startswith((side+'_finger',side+'_palm')));commandP=self.robot.pose(dict(zip(self.layout.names,map(float,nominal))),link);hand=[self.layout.names.index(n) for n in self.layout.groups[side+'_hand']];arm=self.layout.groups[side+'_arm'];ai=[self.layout.names.index(n) for n in arm];error=float(np.max(abs(np.asarray(obs.q)[hand]-self.last_target[hand])));e=self.feedback_states[side].update(self.t-1,float(P[2,3]),low,float(commandP[2,3]),error);trial=nominal.copy()
            if e['active'] and e['goal_z_m']>commandP[2,3]+.0005:
                goal=commandP[:3,3].copy();goal[2]=e['goal_z_m'];seed=nominal[ai];lower=np.maximum(self.layout.lower[ai]+1e-5,self.last_target[ai]-.04);upper=np.minimum(self.layout.upper[ai]-1e-5,self.last_target[ai]+.04)
                def residual(x):
                    d=dict(zip(self.layout.names,map(float,nominal)));d.update(zip(arm,x));T=self.robot.pose(d,link);return np.r_[T[:3,3]-goal,.1*Rotation.from_matrix(commandP[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
                fit=least_squares(residual,np.clip(seed,lower+1e-7,upper-1e-7),bounds=(lower,upper),max_nfev=12);trial[ai]=fit.x;proposals[side]=trial
            records.append(dict(side=side,indices=ai,evidence=e,actual_palm_z_m=float(P[2,3]),lowest_measured_link_z_m=low,parent_command_palm_z_m=float(commandP[2,3])))
        choices=[]
        if len(proposals)==2:
            both=proposals['right'].copy();left=[self.layout.names.index(n) for n in self.layout.groups['left_arm']];both[left]=proposals['left'][left];choices.append(('both',both))
        choices.extend((side,proposals[side]) for side in ('right','left') if side in proposals);target=nominal;selection='parent_control';accepted=False
        for name,proposal in choices:
            candidate,report=tracking_select(self.layout,g,np.asarray(obs.q),self.last_target,proposal)
            if arm_only(self.layout,nominal,candidate) and (not self.split_control_active or np.array_equal(candidate[[self.layout.names.index(n) for group in ('left_arm','left_hand') for n in self.layout.groups[group]]],nominal[[self.layout.names.index(n) for group in ('left_arm','left_hand') for n in self.layout.groups[group]]])):target=candidate;selection=name+':'+report['selected'];accepted=True;break
        for r in records:
            self.event('bilateral_feedback_prospective',side=r['side'],**r['evidence'],actual_palm_z_m=r['actual_palm_z_m'],lowest_measured_link_z_m=r['lowest_measured_link_z_m'],parent_command_palm_z_m=r['parent_command_palm_z_m'],command_changed=bool(np.max(abs(target[r['indices']]-nominal[r['indices']]))>1e-7),accepted=accepted,selection=selection,prediction='unload either observed blocked ACT hand, retain finger commands and partner-task ownership check')
        return np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)[None,:]


HeldParent=Policy
class Policy(HeldParent):
    def act(self,obs):
        action=super().act(obs)
        if self.t>400 and getattr(self,'held_reference_pending',False):
            change=float(np.max(abs(action[0]-self.last_target)))
            if change>1e-7:
                self.event('held_reference_new_command',command_changed=True,difference_from_previous_command_rad=change,prediction='measured held-reference update now changes executed command; actual response still unverified');self.held_reference_pending=False
        return action
