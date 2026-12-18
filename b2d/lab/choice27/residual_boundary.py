"""One-step legal-history warning, independent of sphere identity and score channels."""
import numpy as np

class ResidualWatch:
    def __init__(self):self.previous=None
    def update(self,tick,names,q,last,palm,issued):
        ids=[i for i,n in enumerate(names) if n.startswith('right_finger')]
        q=np.asarray(q);last=np.asarray(last);error=np.abs(q[ids]-last[ids]);j=int(np.argmax(error));growth=None;target_step=None
        if self.previous is not None and tick==self.previous[0]+1:
            growth=float(error[j]-self.previous[1][j]);target_step=float(np.max(abs(last[ids]-self.previous[2])))
        gap=float(np.asarray(palm)[2]-np.asarray(issued)[2]);ready=growth is not None and error[j]>.03 and growth>.01 and target_step<.02 and gap>.001
        self.previous=(int(tick),error.copy(),last[ids].copy())
        return dict(input_cutoff_tick=int(tick),eligible=bool(ready),joint=names[ids[j]],tracking_error_rad=float(error[j]),error_growth_rad=growth,issued_hand_step_rad=target_step,palm_tracking_gap_mm=gap*1000,thresholds=dict(tracking_error_rad=.03,error_growth_rad=.01,issued_hand_step_rad=.02,palm_tracking_gap_mm=1.),forecast_A='continued downward command may exceed a bounded finger joint in next10ticks',forecast_B='cancel downward tracking load and recover finger residual below.03rad in10ticks; retain proximal ACT closure and nextball availability',predicted_B_G=None,contact_certified=False)
