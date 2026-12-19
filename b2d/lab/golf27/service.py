"""Observe the one production call. Never rerun ACT, vision, IK or the shape checker."""
import functools
import numpy as np
from b2d.lab.attempt27.service import AttemptSession, original
from b2d.lab.core import append


def observe_boundary(fn,sink):
    @functools.wraps(fn)
    def wrapped(p,obs,nominal,shaped,enabled=True):
        out,report=fn(p,obs,nominal,shaped,enabled)
        sink(p,dict(nominal=np.asarray(nominal).copy(),shaped=np.asarray(shaped).copy(),returned=np.asarray(out).copy(),report=dict(report)))
        return out,report
    return wrapped


def install():
    import preshape
    from b2d.lab.handoff27 import shape_admission
    if getattr(preshape.Preshape.step,'_golf_observed',False):return
    old=preshape.Preshape.step
    @functools.wraps(old)
    def step(self,p,obs,nominal,raw):
        p._golf_capture=None
        eligible=not self.finished
        out=old(self,p,obs,nominal,raw)
        if p._golf_capture is None and eligible:
            p._golf_capture=dict(nominal=np.asarray(nominal).copy(),shaped=np.asarray(out).copy(),returned=np.asarray(out).copy(),report=dict(arrived=True,changed=False,decision='frozen_reference_or_finished'))
        return out
    step._golf_observed=True;preshape.Preshape.step=step
    shape_admission.boundary=observe_boundary(shape_admission.boundary,lambda p,v:setattr(p,'_golf_capture',v))


class GolfSession(AttemptSession):
    def instrument(self,p):
        super().instrument(p);install()
    def dispatch(self,request):
        if request['command']!='get_action_chunk':return super().dispatch(request)
        self.policy._golf_capture=None;tick=self.tick
        result=super().dispatch(request)
        p=self.policy;c=p._golf_capture
        out=dict(tick=tick,episode=self.episode,arrived=c is not None,nominal=None,shaped=None,returned=None,report=None,issued=np.asarray(p.last_target).tolist(),changed_final_indices=[],propagation='not_reached',extra_ACT_calls=0)
        if c is not None:
            for k in ('nominal','shaped','returned'):out[k]=c[k].tolist()
            out['report']=c['report'];idx=np.flatnonzero(abs(c['returned']-c['shaped'])>1e-7)
            same=bool(np.all(abs(np.asarray(p.last_target)[idx]-c['returned'][idx])<=1e-6))
            out['propagation']='unchanged_to_final' if len(idx) and same else 'later_layer_changed' if len(idx) else 'already_equal_or_protection_retained_parent'
            out['changed_final_indices']=idx.tolist() if same else []
        append(self.run/'audit/golf27_layers.jsonl',out)
        return result

if __name__=='__main__':
    original.LabSession=GolfSession;original.main()
