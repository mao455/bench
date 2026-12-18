"""Read-only pre-action prediction beside the unchanged frozen controller."""
import time,hashlib
import numpy as np
from b2d.lab import service as original
from b2d.lab.skill27.service import SkillSession
from b2d.control import Obs
from b2d.lab.core import append
from .boundary import boundary
from .reference_watch import ReferenceWatch
from .residual_boundary import ResidualWatch
from .thumb_boundary import references as thumb_references, forecast as thumb_forecast
class ChoiceSession(SkillSession):
    def dispatch(self,request):
        if request['command']=='reset':self.prediction_written=False;self.thumb_prediction_written=False;self.reference_watch=ReferenceWatch();self.residual_watch=ResidualWatch()
        p=self.policy
        if request['command']=='get_action_chunk' and self.tick>=400 and not getattr(self,'prediction_written',False) and getattr(p,'downstream',False) and getattr(p,'bridge_done',False) and not getattr(p,'owned',False) and not getattr(p,'downstream_stopped',False):
            obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict));q=dict(zip(p.layout.names,map(float,obs.q)))
            pred=boundary(p.robot,p.routes.geometry,q,p.golf_local)
            append(self.run/'audit/choice27_predictions.jsonl',dict(sequence=0,input_cutoff_tick=self.tick,wall_monotonic=time.monotonic(),before_policy_call=True,known_before_action=True,q_sha256=hashlib.sha256(obs.q.tobytes()).hexdigest(),rgb_sha256={n:hashlib.sha256(v.tobytes()).hexdigest() for n,v in obs.rgb.items()},**pred));self.prediction_written=True
        if request['command']=='get_action_chunk' and self.tick>=400 and getattr(p,'downstream',False) and getattr(p,'bridge_done',False) and not getattr(p,'owned',False) and not getattr(p,'downstream_stopped',False):
            obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict));measured=p.robot.pose(dict(zip(p.layout.names,map(float,obs.q))));issued=p.robot.pose(dict(zip(p.layout.names,map(float,p.last_target))))
            if not hasattr(self,'residual_watch'):self.residual_watch=ResidualWatch()
            r=self.residual_watch.update(self.tick,p.layout.names,obs.q,p.last_target,measured[:3,3],issued[:3,3])
            append(self.run/'audit/choice27_residual_predictions.jsonl',dict(before_policy_call=True,wall_monotonic=time.monotonic(),**r))
        cap=getattr(p,'capture_replacement',None)
        if request['command']=='get_action_chunk' and cap is not None and not cap.done:
            obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict));measured=p.robot.pose(dict(zip(p.layout.names,map(float,obs.q))));issued=p.robot.pose(dict(zip(p.layout.names,map(float,p.last_target))))
            if not hasattr(self,'reference_watch'):self.reference_watch=ReferenceWatch()
            r=self.reference_watch.update(self.tick,measured[:3,3],issued[:3,3],cap.goal,cap.phase)
            append(self.run/'audit/choice27_reference_predictions.jsonl',dict(before_policy_call=True,wall_monotonic=time.monotonic(),**r))
        capture_thumb=request['command']=='get_action_chunk' and self.tick>=400 and not getattr(self,'thumb_prediction_written',False) and hasattr(p,'preshape')
        if capture_thumb:
            thumb_tick=self.tick;thumb_previous=p.last_target.copy()
            thumb_q=Obs.from_remote(original.clean_packet(request['observation'],self.strict)).q.copy()
        result=super().dispatch(request)
        raw=getattr(p,'choice27_raw_ACT_proposal',None)
        if capture_thumb and raw is not None and p.preshape.started:
            a,b=thumb_references(p.layout.names,raw)
            append(self.run/'audit/choice27_thumb_predictions.jsonl',dict(sequence=0,input_cutoff_tick=thumb_tick,known_before_action=True,after_single_policy_call_before_RPC_reply=True,wall_monotonic=time.monotonic(),predictor_inputs=dict(names=list(p.layout.names),baseline=a.tolist(),folded=b.tolist()),q_measured=thumb_q.tolist(),last_issued=thumb_previous.tolist(),raw_ACT_proposal=raw.tolist(),**thumb_forecast(p.routes.geometry,p.layout.names,a,b)))
            self.thumb_prediction_written=True
        return result
if __name__=='__main__':
    original.LabSession=ChoiceSession;original.main()
