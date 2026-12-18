"""Repeat the same right distal shape on later ACT-commanded cycles."""
import numpy as np
from b2d.lab.choice27.recurrent_boundary import eligibility,shape_forecast
from tracking_guard import checked
from recurrent_mode import ENABLED
class RecurrentShape:
    def __init__(self):
        self.ready=False;self.mode='original';self.open_low=None;self.low=None;self.peak_z=None;self.history=[];self.initial=None;self.peak=None;self.closed=False;self.cycle=0;self.release_low=None
    def step(self,p,obs,nominal,raw):
        tick=p.t-1;names=p.layout.names;q=np.asarray(obs.q);last=p.last_target.astype(float);g=p.routes.geometry
        distal=[names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in [3,4]];prox=[names.index(f'right_finger{k}_joint1') for k in range(2,6)];goals=np.array([.6,.5]*4);mean=float(np.mean(raw[prox]));palm=p.robot.pose(dict(zip(names,map(float,q))));z=float(palm[2,3])
        if not p.preshape.finished:
            if p.preshape.releasing:self.open_low=mean if self.open_low is None else min(self.open_low,mean)
            return nominal
        if not self.ready:
            self.ready=True;self.mode='released';self.low=mean if self.open_low is None else min(self.open_low,mean);self.peak_z=z;self.history=[(tick,z)]
            p.event('choice27_recurrent_scope_ready',input_cutoff_tick=tick,enabled=ENABLED,released_minimum_rad=self.low,palm_z_m=z);return nominal
        if self.history and self.history[-1][0]!=tick-1:self.history=[]
        history_ok=len(self.history)>=2 and self.history[-2][0]==tick-2
        previous=self.history[-1][1] if self.history else z;earlier=self.history[-2][1] if history_ok else previous
        self.history.append((tick,z));self.history=self.history[-2:]
        if self.mode=='released':
            self.low=min(self.low,mean);self.peak_z=max(self.peak_z,z)
            inputs=dict(proximal_mean_rad=mean,released_minimum_rad=self.low,palm_z_m=z,released_peak_z_m=self.peak_z,previous_z_m=previous,earlier_z_m=earlier,consecutive_history=history_ok)
            decision=eligibility(inputs)
            p.event('choice27_recurrent_eligibility',input_cutoff_tick=tick,before_divergent_action=True,enabled=ENABLED,condition_inputs=inputs,**decision)
            if not decision['eligible']:return nominal
            baseline=nominal.copy();baseline[distal]=raw[distal];folded=baseline.copy();folded[distal]=goals
            p.event('choice27_recurrent_prediction',input_cutoff_tick=tick,before_divergent_action=True,enabled=ENABLED,condition_inputs=inputs,predictor_inputs=dict(names=list(names),baseline=baseline.tolist(),folded=folded.tolist()),q_measured=q.tolist(),last_issued=last.tolist(),raw_ACT_proposal=raw.tolist(),**shape_forecast(g,names,baseline,folded))
            self.cycle+=1;self.initial=self.low;self.peak=mean;self.closed=bool(mean-self.low>=.15);self.mode='active'
            p.event('choice27_recurrent_shape_trigger',input_cutoff_tick=tick,before_divergent_action=True,enabled=ENABLED,cycle=self.cycle,closure_baseline_rad=self.initial,already_closed_excursion=self.closed,condition=decision)
        if self.mode=='active':
            self.peak=max(self.peak,mean);self.closed=bool(self.closed or self.peak>=self.initial+.15)
            if self.closed and mean<=self.peak-.20:
                self.mode='releasing';self.release_low=mean
                p.event('choice27_recurrent_release_intent',input_cutoff_tick=tick,enabled=ENABLED,cycle=self.cycle,mean_rad=mean,peak_rad=self.peak)
        if self.mode=='releasing':self.release_low=min(self.release_low,mean)
        desired=raw[distal] if self.mode=='releasing' else goals;proposal=nominal.copy();proposal[distal]=last[distal]+np.clip(desired-last[distal],-.06,.06)
        valid,bad,samples=checked(g,names,q,proposal);finish=bool(self.mode=='releasing' and np.max(abs(proposal[distal]-raw[distal]))<1e-5 and valid)
        target=proposal if ENABLED and valid else nominal
        p.event('choice27_recurrent_shape_command',input_cutoff_tick=tick,enabled=ENABLED,cycle=self.cycle,phase=self.mode,accepted=bool(valid),actually_applied=bool(ENABLED and valid),proposal_difference_rad=float(np.max(abs(proposal-nominal))),actual_difference_rad=float(np.max(abs(target-nominal))),proposal_distal_step_rad=float(np.max(abs(proposal[distal]-last[distal]))),measured_distal_rad=q[distal].tolist(),issued_distal_rad=target[distal].tolist(),raw_ACT_distal_rad=raw[distal].tolist(),path_samples=samples,blocking_pairs=bad,extra_ACT_calls=0)
        if finish:
            self.mode='released';self.low=self.release_low;self.peak_z=z;self.history=[(tick,z)]
            p.event('choice27_recurrent_release_finished',input_cutoff_tick=tick,enabled=ENABLED,cycle=self.cycle,released_minimum_rad=self.low)
        other=[i for i in range(len(names)) if i not in distal];assert np.array_equal(target[other],nominal[other])
        return target
