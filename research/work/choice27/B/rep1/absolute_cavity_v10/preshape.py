"""Precontact hand shaping with an optional ACT capture-region reference."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from tracking_guard import checked
from preshape_mode import COMPENSATE
from b2d.lab.choice27.preshape_boundary import forecast

def cavity(geometry,names,q):
    poses=geometry.poses(dict(zip(names,map(float,q))))
    opposite=np.mean([poses[f'right_finger{k}_tip_link'][:3,3] for k in range(2,6)],axis=0)
    return .5*(poses['right_finger1_tip_link'][:3,3]+opposite)

class Preshape:
    def __init__(self):
        self.started=False;self.finished=False;self.releasing=False;self.initial=None;self.peak=None;self.closed_seen=False
    def step(self,p,obs,nominal,raw):
        if self.finished:return nominal
        names=p.layout.names;tick=p.t-1;g=p.routes.geometry;q=np.asarray(obs.q);last=p.last_target.astype(float)
        distal=[names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in [3,4]]
        goals=np.array([.6,.5]*4);prox=[names.index(f'right_finger{k}_joint1') for k in range(2,6)]
        mean=float(np.mean(raw[prox]))
        if not self.started:
            self.started=True;self.initial=mean;self.peak=mean
            original=nominal.copy();original[distal]=raw[distal];reference_arm=[names.index(n) for n in p.layout.groups['right_arm']];original[reference_arm]=raw[reference_arm];folded=original.copy();folded[distal]=goals
            drift=cavity(g,names,folded)-cavity(g,names,original);magnitude=float(np.linalg.norm(drift)*1000)
            zone='C_favored' if magnitude>13.5 else 'no_compensation_advantage_predicted' if magnitude<7.5 else 'unknown'
            p.event('choice27_preshape_prediction',before_divergent_action=True,input_cutoff_tick=tick,compensate=COMPENSATE,predictor_inputs=dict(names=list(names),nominal_reference=original.tolist(),folded_reference=folded.tolist()),q_measured=q.tolist(),last_issued=last.tolist(),raw_ACT_proposal=raw.tolist(),ACT_role='one actual proposal, arm and proximal control still ACT',**forecast(g,names,original,folded))
            p.event('choice27_preshape_trigger',before_divergent_action=True,input_cutoff_tick=tick,compensate=COMPENSATE,distal_goals_rad=goals.tolist(),commanded_proximal_mean_rad=mean)
        self.peak=max(self.peak,mean)
        if self.peak>=self.initial+.15:self.closed_seen=True
        if self.closed_seen and mean<=self.peak-.20 and not self.releasing:
            self.releasing=True;p.event('choice27_preshape_release',input_cutoff_tick=tick,reason='ACT proximal command opened after closure excursion; not a held-ball observation',mean_rad=mean,peak_rad=self.peak)
        target=nominal.copy();desired=raw[distal] if self.releasing else goals
        target[distal]=last[distal]+np.clip(desired-last[distal],-.06,.06)
        finishing=self.releasing and np.max(abs(target[distal]-raw[distal]))<1e-5
        ai=[names.index(n) for n in p.layout.groups['right_arm']];arm=p.layout.groups['right_arm'];fit=None;reason='distal_only'
        original=nominal.copy();original[distal]=raw[distal];original[ai]=raw[ai]
        reference_folded=target.copy();reference_folded[ai]=raw[ai]
        wanted=cavity(g,names,original);uncorrected=cavity(g,names,reference_folded)
        if COMPENSATE:
            P=p.robot.pose(dict(zip(names,map(float,original))));goal=P[:3,3]+wanted-uncorrected;seed=last[ai];lo=np.maximum(p.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,seed+.04)
            def residual(x):
                d=dict(zip(names,map(float,target)));d.update(zip(arm,x));T=p.robot.pose(d)
                return np.r_[T[:3,3]-goal,.12*Rotation.from_matrix(P[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
            fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);target[ai]=fit.x;reason='cavity_compensated'
            if np.max(abs(target[ai]-q[ai]))>.08:target[ai]=nominal[ai];reason='arm_tracking_rejected_distal_only'
        valid,bad,samples=checked(g,names,q,target)
        if not valid:target=nominal.copy();reason='path_rejected_keep_parent'
        if finishing and valid:
            self.finished=True;p.event('choice27_preshape_finished',input_cutoff_tick=tick)
        changed=distal+(ai if COMPENSATE else []);other=[i for i in range(len(names)) if i not in changed];assert np.array_equal(target[other],nominal[other])
        p.event('choice27_preshape_command',input_cutoff_tick=tick,compensate=COMPENSATE,selection=reason,accepted=valid,releasing=self.releasing,command_difference_from_parent_rad=float(np.max(abs(target-nominal))),distal_step_rad=float(np.max(abs(target[distal]-last[distal]))),arm_step_rad=float(np.max(abs(target[ai]-last[ai]))),arm_tracking_rad=float(np.max(abs(target[ai]-q[ai]))),wanted_cavity_m=wanted.tolist(),uncorrected_cavity_m=uncorrected.tolist(),issued_cavity_m=cavity(g,names,target).tolist(),measured_cavity_m=cavity(g,names,q).tolist(),cavity_residual_mm=float(np.linalg.norm(cavity(g,names,target)-wanted)*1000),path_samples=samples,blocking_pairs=bad,reference_arm_source='absolute_raw_ACT',extra_ACT_calls=0,raw_ACT_proposal=raw.tolist(),preoverride_nominal=nominal.tolist())
        return target
