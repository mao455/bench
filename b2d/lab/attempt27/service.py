"""Read-only layer instrumentation around one real policy call, no extra ACT calls."""
import functools,hashlib
import numpy as np
from b2d.lab import service as original
from b2d.lab.skill27.service import SkillSession
from b2d.lab.core import append,sha
from b2d.control import Obs

def legal_controller_state(policy):
 def serial(value):
  if isinstance(value,np.ndarray):return value.tolist()
  if isinstance(value,np.generic):return value.item()
  if isinstance(value,(tuple,list)):return [serial(v) for v in value]
  if isinstance(value,dict):return {str(k):serial(v) for k,v in value.items()}
  if value is None or isinstance(value,(bool,int,float,str)):return value
  return None
 fields=['t','mode','age','radius','C','B','confirm','goal','attempts','last_visible','last_center','velocity','initial_center','lift_origin','held_local','start_R','cart_ref','cart_step','carry_local','loss_count','recoveries','box_seen','capture_R','box_history','box_anchor','box_anchor_samples','box_anchor_tick','route_target','route_center','route_attempts','reclaim_C','reclaim_count','downstream','bridge_done','owned','skill_phase','skill_age','golf_done','golf_low','golf_correction']
 state={k:serial(getattr(policy,k)) for k in fields if hasattr(policy,k)}
 if hasattr(policy,'support_source'):
  model=policy.support_source;state['support_source']={k:serial(getattr(model,k)) for k in ['attempted','observed','plane','calibration']}
 return state

class AttemptSession(SkillSession):
 def instrument(self,p):
  if getattr(p,'_attempt_instrumented',False):return
  p._attempt_instrumented=True;p._attempt_layers=[];p._attempt_raw=None
  for cls in type(p).__mro__:
   fn=cls.__dict__.get('act')
   if fn is None or getattr(fn,'_attempt_wrapped',False):continue
   def make(f,label):
    @functools.wraps(f)
    def wrapped(obj,obs):
     a=f(obj,obs)
     if hasattr(obj,'_attempt_layers'):obj._attempt_layers.append(dict(layer=label,command=np.asarray(a)[0].tolist()))
     return a
    wrapped._attempt_wrapped=True;return wrapped
   setattr(cls,'act',make(fn,cls.__module__+'.'+cls.__name__))
  if hasattr(p,'load_actor'):
   old=p.load_actor
   def load():
    old();get=p.actor.get_action
    def get_action(obs):
     before=getattr(p.actor,'t',None);raw=get(obs);p._attempt_raw=np.asarray(raw).copy()
     chunk=getattr(p.actor,'all_actions',None)
     if chunk is not None:
      p._attempt_network=chunk.detach().cpu().numpy().copy()
      p._attempt_network_denormalized=np.asarray(p.actor.post_process(p._attempt_network)).copy()
      p._attempt_aggregation=dict(actor_tick_before=before,actor_tick_after=getattr(p.actor,'t',None),temporal_agg=getattr(p.actor,'temporal_agg',None),temporal_agg_k=getattr(p.actor,'temporal_agg_k',None),predicted_chunk_length=getattr(p.actor,'num_queries',None))
     return raw
    p.actor.get_action=get_action
   p.load_actor=load
 def dispatch(self,request):
  if request['command']!='get_action_chunk':return super().dispatch(request)
  p=self.policy;self.instrument(p);p._attempt_layers=[];p._attempt_raw=None;p._attempt_network=None
  obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict));tick=self.tick;last=None if p.last_target is None else p.last_target.copy();queries=getattr(p,'act_queries',0);state_before=legal_controller_state(p)
  result=super().dispatch(request)
  raw=p._attempt_raw;named=None;equivalent=None;bounded=None
  if raw is not None:
   named=raw[0,p.from_model].copy();equivalent=named.copy()
   for group in ['right_arm','left_arm']:
    for name in p.layout.groups[group]:
     i=p.layout.names.index(name);v=[equivalent[i]+2*np.pi*k for k in [-1,0,1] if p.layout.lower[i]<equivalent[i]+2*np.pi*k<p.layout.upper[i]]
     if v:equivalent[i]=min(v,key=lambda x:abs(x-(obs.q[i] if last is None else last[i])))
   bounded=np.clip(equivalent,p.layout.lower+1e-5,p.layout.upper-1e-5)
  network=None
  if getattr(p,'_attempt_network',None) is not None:
   dest=self.run/'audit/ACT_network_chunks'/f'{self.episode}_{tick:04d}.npz';dest.parent.mkdir(exist_ok=True)
   np.savez_compressed(dest,normalized=p._attempt_network,denormalized=p._attempt_network_denormalized,model_joint_names=np.asarray(p.component['training_joint_names']))
   network=dict(file=str(dest.relative_to(self.run)),sha256=sha(dest),**p._attempt_aggregation)
  def pack(x):return None if x is None else x.tolist()
  append(self.run/'audit/attempt27_layers.jsonl',dict(tick=tick,episode=self.episode,legal_controller_state_before_observe=state_before,names=list(p.layout.names),q=obs.q.tolist(),last_command=pack(last),ACT_network_output=network,ACT_output_model_order=pack(raw),ACT_output_named=pack(named),equivalent_angles=pack(equivalent),clipped_proposal=pack(bounded),layers=p._attempt_layers,issued=p.last_target.tolist(),ACT_calls=getattr(p,'act_queries',0)-queries,rgb_sha256={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in obs.rgb.items()},scope='ACT output after its internal temporal aggregation and denormalization, before arm equivalence and joint clipping; original existing all_actions tensor copied without any extra network call; pre-aggregation chunks saved separately'))
  return result
if __name__=='__main__':original.LabSession=AttemptSession;original.main()
