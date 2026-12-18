"""Bind actual controller replays and independent forecast checks to candidate hashes."""
import json
import sys
import numpy as np
from b2d.lab.core import read,write
from b2d.lab.reach27.geometry import Geometry
from .state import SP,CANDIDATES,candidate_hash
from .preopen_boundary import forecast
from .warm_capture_cutoff import equivalent


def logs(path):
 out=[]
 for line in path.read_text().splitlines():
  try:e=json.loads(line)
  except ValueError:continue
  if 'skill_event' in e:out.append(e)
 return out


def build():
 names=['away_capture_v15r','issued_gate_v16','preopen_return_v17'];g=Geometry()
 sys.path.insert(0,str(CANDIDATES/names[0]));from capture_space import corridor
 old=np.load(SP/'away_capture_v15_C057_actual_policy.npz')['actions'];A=np.load(SP/'away_capture_v15r_C057_actual_policy.npz')['actions'];assert np.array_equal(A,old)
 summaries=[]
 for name in names:
  checks=[];first400=[]
  for cid in ['C057','C053']:
   stem=SP/f'{name}_{cid}_actual_policy';actions=np.load(str(stem)+'.npz')['actions'];refstem=SP/f'{names[0]}_{cid}_actual_policy';ref=np.load(str(refstem)+'.npz')['actions']
   data=read(str(stem)+'.json');refdata=read(str(refstem)+'.json')
   assert np.array_equal(actions[:400],ref[:400]) and data['states'][:400]==refdata['states'][:400]
   first400.append(dict(card=cid,commands_equal=True,states_equal=True,ACT_calls_at400=data['states'][399]['act_queries']))
   ev=logs(stem.with_suffix('.log'));pred=[e for e in ev if e['skill_event']=='choice27_preopen_prediction']
   for e in pred:
    v=e['predictor_inputs'];t=e['input_cutoff_tick'];assert np.array_equal(actions[t],v['final_target']) and np.array_equal(actions[t-1],v['previous_target'])
    def call(v):return forecast(g,v['names'],v['q_measured'],v['previous_target'],v['final_target'],v['sphere_m'],v['local_capture_m'],v['radius_m'],v['settled'],v['previous_confirmation_count'],corridor)
    computed=call(v);again=call(dict(v,future_object=[999]*3,future_score=True));assert equivalent(computed,e) and equivalent(computed,again)
   delta=np.max(abs(actions-ref),axis=1);diff=np.flatnonzero(delta>1e-8)
   checks.append(dict(card=cid,frames=len(actions),first_actual_command_difference=None if not len(diff) else int(diff[0]),max_across_method_difference_rad=float(delta.max()),prediction_rows_verified=len(pred),ACT_calls=data['states'][-1]['act_queries']))
  ref=np.load(SP/f'{names[0]}_C053_preopen_state.npz')['actions'];normal=np.load(SP/f'{name}_C053_preopen_state.npz')['actions'];assert np.array_equal(ref,normal)
  result=dict(candidate_hash=candidate_hash(CANDIDATES/name),legal_inputs_only=True,actual_offline_command_divergence=any(r['first_actual_command_difference'] is not None for r in checks),first400=first400,recorded_full_policy=checks,normal_live_handoff_commands_equal=True,normal_live_handoff_source='C053',scope='Full Policy.act on same recorded JPEG/q; separate actual Policy.act from live preopen with recorded legal detector outputs. C053 JPEG full replay never reached downstream, so normal loaded preservation comes only from the live-handoff replay. Across-method difference is not one-step slew. Parent q after fork is not child physics.')
  write(SP/f'{name}_first400_identity.json',result);write(SP/f'{name}_divergence.json',result);summaries.append(dict(name=name,checks=checks))
 print(json.dumps(summaries,ensure_ascii=False,indent=2))


if __name__=='__main__':build()
