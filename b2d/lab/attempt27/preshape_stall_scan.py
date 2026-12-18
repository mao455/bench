"""Discover failed preparation from actual legal observations before choosing."""
from b2d.lab.core import read,write,LAB
from b2d.lab.reach27.geometry import events
from .state import SP,mutex
from .preparation import PreparationContinuation

def find(run,episode):
 ev=events(run,episode);preshape={e['tick']:e for e in ev if e['skill_event']=='choice27_preshape_command'};lateral={e['tick']:e for e in ev if e['skill_event']=='golf_lateral_prospective'};trigger=next((e for e in ev if e['skill_event']=='choice27_preshape_trigger'),None)
 if trigger is None:return []
 initial=trigger['commanded_proximal_mean_rad'];peak=initial;continuation=PreparationContinuation();out=[];names=next((e.get('predictor_inputs',{}).get('names') for e in ev if e['skill_event']=='choice27_preshape_prediction'),None)
 if names is None:return []
 indices=[names.index(f'right_finger{k}_joint1') for k in range(2,6)];closed=False
 for t,e in sorted(preshape.items()):
  if t<=trigger['tick']:continue
  raw=e.get('raw_ACT_proposal');d=lateral.get(t,{})
  if raw is None:continue
  mean=sum(raw[i] for i in indices)/len(indices);peak=max(peak,mean);closed=closed or peak>=initial+.15
  report=continuation.observe(t,True,closed,e.get('releasing',False),d.get('center_m'),d.get('observation_age_ticks'),d.get('prior_capture_anchor_m'),1190-t)
  if report['cancel']:
   out.append(dict(kind='preparation_without_approach_progress',first_tick=report['window_ticks'][0],confirmation_tick=t,earliest_decision='continue imposing finger preparation although current observation cannot verify approach progress',lost_delivery=True,report=report,scope='shared online-legal progress test; no physical benefit inferred'));break
 return out

def choose(records):
 cases=[dict(run=r['run'],layout=r.get('layout'),event=e) for r in records for e in r.get('events',[]) if e.get('kind')=='preparation_without_approach_progress']
 return dict(next_method='cancel_unproductive_preparation' if cases else 'inspect_capture_geometry',counterexamples=cases)

def main():
 records=read(SP/'problem_evidence.json');new=[]
 for r in records:
  if r.get('layout') is None or not (LAB/'runs'/r['run']/'policy.log').exists():continue
  ev=find(LAB/'runs'/r['run'],r['layout'])
  if ev:new.append(dict(run=r['run'],layout=r['layout'],events=ev))
 from .research_loop import merge_records
 with mutex():merged=merge_records(read(SP/'problem_evidence.json'),new);write(SP/'problem_evidence.json',merged)
 a=choose(merged);b=choose([dict(r,events=[e for e in r.get('events',[]) if e.get('kind')!='preparation_without_approach_progress']) for r in merged]);write(SP/'preparation_choice_test.json',dict(with_counterexamples=a,without_counterexamples=b,choice_changed=a['next_method']!=b['next_method']));write(SP/'preparation_stall_scan.json',dict(records=new,scanned_records=len(records),scope='all available histories, no object identity or case-number constants in decision; no observed effect of cancellation yet'))
 print('preparation candidates',[(r['layout'],r['events'][0]['confirmation_tick']) for r in new],flush=True)
if __name__=='__main__':main()
