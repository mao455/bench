"""Short-horizon named joint-limit forecast using legal encoder history only."""
import numpy as np


def forecast(inputs):
    names=inputs['names'];q=np.asarray(inputs['q'],float);last=np.asarray(inputs['last'],float);lower=np.asarray(inputs['lower'],float)
    previous=inputs['previous'];earlier=inputs['earlier'];rows=[]
    if previous is None or earlier is None:
        return dict(eligible=False,reason='two_prior_samples_required',joint=None,rows=rows,horizon_ticks=5,forecast_G=None)
    previous=np.asarray(previous,float);earlier=np.asarray(earlier,float)
    for j,name in enumerate(names):
        reverse=float(last[j]-q[j]);speed=max(0.,float(previous[j]-q[j]));old_speed=max(0.,float(earlier[j]-previous[j]));margin=float(q[j]-lower[j]);tti=margin/max(speed,1e-12)
        eligible=reverse>.03 and speed>.01 and old_speed>.01 and 0<tti<=5
        rows.append(dict(joint=name,eligible=bool(eligible),q_rad=float(q[j]),lower_rad=float(lower[j]),last_target_rad=float(last[j]),signed_reverse_error_rad=reverse,negative_step_rad=speed,previous_negative_step_rad=old_speed,remaining_margin_rad=margin,linear_ticks_to_limit=tti))
    selected=next((r for r in rows if r['eligible']),None)
    return dict(eligible=selected is not None,reason='measured_reverse_trend_reaches_lower_limit_within5ticks' if selected else 'no_qualified_limit_trend',joint=None if selected is None else selected['joint'],rows=rows,horizon_ticks=5,forecast_G=None)


class ThumbLimitWatch:
    def __init__(self):self.history=[]
    def update(self,tick,names,q,last,lower):
        ids=[names.index(f'right_finger1_joint{j}') for j in [2,3,4]]
        current=np.asarray(q,float)[ids]
        if self.history and self.history[-1][0]!=tick-1:self.history=[]
        inputs=dict(names=[names[i] for i in ids],q=current.tolist(),last=np.asarray(last,float)[ids].tolist(),lower=np.asarray(lower,float)[ids].tolist(),previous=self.history[-1][1] if self.history else None,earlier=self.history[-2][1] if len(self.history)>=2 else None)
        result=dict(input_cutoff_tick=int(tick),predictor_inputs=inputs,**forecast(inputs))
        self.history.append((int(tick),current.tolist()));self.history=self.history[-2:]
        return result
