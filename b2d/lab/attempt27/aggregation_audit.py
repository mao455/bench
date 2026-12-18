"""Reconstruct actual aggregation from saved original network chunks, no ACT call."""
import sys,numpy as np
from b2d.lab.core import LAB,read,write,lines
from .state import SP

def main(ids):
 summaries=[]
 for cid in ids:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];history=[];rows=[]
  for r in lines(run/'audit/attempt27_layers.jsonl'):
   info=r.get('ACT_network_output')
   if info is None:continue
   t=info['actor_tick_before'];Q=info['predicted_chunk_length'];k=info['temporal_agg_k']
   if t==0:history=[]
   data=np.load(run/info['file']);n=data['normalized'][0];d=data['denormalized'][0];history.append((t,r['tick'],n,d));history=[v for v in history if 0<=t-v[0]<Q]
   valid=[v for v in history if np.all(v[2][t-v[0]]!=0)];pred=np.array([v[3][t-v[0]] for v in valid]);w=np.exp(-k*np.arange(len(valid)));w=w/w.sum();old=np.sum(pred*w[:,None],axis=0);new=np.sum(pred*w[::-1,None],axis=0);actual=np.array(r['ACT_output_model_order'])[0];age=np.array([r['tick']-v[1] for v in valid]);entry=dict(tick=r['tick'],actor_tick=t,chunk_length=Q,history_sources=len(valid),oldest_policy_tick=valid[0][1],newest_policy_tick=valid[-1][1],effective_policy_age_ticks=float(w@age),recent_weight_effective_age_ticks=float(w[::-1]@age),weight_on_last10=float(w[-10:].sum()),reconstruction_error_rad=float(abs(old-actual).max()),reweighted_difference_rad=float(abs(new-old).max()),original_raw=old.tolist(),recent_raw=new.tolist(),q=r['q'],source_ticks=[v[1] for v in valid],weights=w.tolist());rows.append(entry)
  write(SP/f'{cid}_aggregation_audit.json',dict(card=cid,run=run.name,rows=rows,scope='actual existing network chunks, original aggregate reproduced; changed weights are only a numerical alternative, not physical improvement'))
  summary=dict(card=cid,frames=len(rows),chunk_lengths=sorted(set(r['chunk_length'] for r in rows)),max_reconstruction_error_rad=max([r['reconstruction_error_rad'] for r in rows],default=0),effective_age_range_ticks=[min([r['effective_policy_age_ticks'] for r in rows],default=0),max([r['effective_policy_age_ticks'] for r in rows],default=0)],last10_mass_min=min([r['weight_on_last10'] for r in rows],default=0),max_weight_change_rad=max([r['reweighted_difference_rad'] for r in rows],default=0));summaries.append(summary);print(summary,flush=True)
 write(SP/'ACT_aggregation_summary.json',summaries)
if __name__=='__main__':main(sys.argv[1:])
