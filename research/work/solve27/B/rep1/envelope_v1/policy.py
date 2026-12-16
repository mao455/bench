"""ACT-assisted feedback grasp: replace nearly straight distal fingers by enclosure.
Only legal observations. No scene positions, trajectory, episode or evaluator input.
"""
import json
import numpy as np
from b2d.lab.act_adapter import OfficialACT
class Policy(OfficialACT):
    def reset(self):
        super().reset();self.contact_count={'left':0,'right':0}
    def act(self,obs):
        proposal=super().act(obs)[0]
        # Invalid native proposals remain errors, never silently clipped.
        self.layout.pack(self.layout.unpack(proposal))
        if self.t==1:return self.last_target[None,:].copy()
        target=self.layout.unpack(proposal);measured=self.layout.unpack(obs.q);prior=self.layout.unpack(self.last_target)
        for side in ('left','right'):
            hand=side+'_hand';prox=[f'{side}_finger{i}_joint1' for i in range(2,6)]
            residual=float(np.median([prior[hand][n]-measured[hand][n] for n in prox]))
            self.contact_count[side]=self.contact_count[side]+1 if residual>.20 else 0
            # ACT provides the intended close/release phase; actual flexion and
            # sustained tracking resistance set the enclosure amount.
            close=float(np.mean([proposal[self.layout.names.index(n)] for n in prox]))
            actual=float(np.mean([measured[hand][n] for n in prox]))
            intent=1/(1+np.exp(-10*(close-.65)))
            observed=1/(1+np.exp(-10*(actual-.20)))
            gate=intent*max(observed,.55 if self.contact_count[side]>=3 else 0.)
            for finger in range(2,6):
                for joint,angle in ((3,.65),(4,.45)):
                    n=f'{side}_finger{finger}_joint{joint}'
                    target[hand][n]=(1-gate)*target[hand][n]+gate*angle
            if self.t%20==0:print(json.dumps({'enclosure':side,'query':self.t,'residual_proxy_rad':residual,'gate':gate,'contact_claim':False}),flush=True)
        desired=self.layout.pack(target)
        # Explicit slew-constrained interpolation between two feasible targets.
        # Bounds are checked at both endpoints and by the final packer.
        delta=desired-self.last_target
        for group,names in self.layout.groups.items():
            inds=[self.layout.names.index(n) for n in names];limit=.045 if 'arm' in group else .10
            alpha=min(1.,limit/(float(np.max(np.abs(delta[inds])))+1e-12))
            desired[inds]=self.last_target[inds]+alpha*delta[inds]
        return self.layout.pack(self.layout.unpack(desired))[None,:]
