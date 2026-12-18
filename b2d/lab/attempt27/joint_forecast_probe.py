"""Offline audit of whether legal encoder history warns before diagnostic excess.
The frozen two-tick linear screen is not a guarantee or a physical rollout.
"""
import numpy as np
from b2d.lab.core import read,write,LAB
from .signals import SP,extract,blocks

def forecast(q,previous,lower,upper):
 q=np.asarray(q);delta=q-np.asarray(previous);projected=q+2*delta;ex=np.maximum(np.maximum(np.asarray(lower)-q,q-np.asarray(upper)),0);pred=np.maximum(np.maximum(np.asarray(lower)-projected,projected-np.asarray(upper)),0)
 return (pred>.005)&(ex<=.005),projected

def main():
 allrows=read(SP/'all_scan_radii_corrected.json');selected=[];layouts=set()
 for r in allrows:
  if r.get('study')!='choice27' or not r.get('stages') or r.get('layout') in layouts or not 1601<=r.get('layout',0)<=1999:continue
  layouts.add(r['layout']);selected.append(r)
  if len(selected)==20:break
 plan=SP/'joint_forecast_probe_plan.json'
 if not plan.exists():write(plan,dict(records=[dict(run=r['run'],layout=r['layout']) for r in selected],horizon_ticks=2,diagnostic_excess_rad=.005,matching_future_window_ticks=10,positive='warning precedes onset of >0.005rad measured excursion',negative='warnings without an onset within10ticks are unmatched, not successes',scope='20Hz history, no guarantee about unsampled60Hz motion; output not connected to control'))
 out=[]
 for r in selected:
  run=LAB/'runs'/r['run'];x,m=extract(run,r['layout']);layout=read(run/f'audit/layout_episode_{r["layout"]:06d}.json');warn=np.zeros_like(x['q'],bool)
  for t in range(1,len(warn)):warn[t],_=forecast(x['q'][t],x['q'][t-1],layout['lower'],layout['upper'])
  events=[];unmatched=0;onsets=set()
  for j,n in enumerate(m['names']):
   if 'finger' not in n:continue
   for a,b in blocks(x['ex'][:,j]>.005):
    prior=np.flatnonzero(warn[max(1,a-10):a,j])+max(1,a-10);onsets.add((j,a));events.append(dict(joint=n,onset_tick=a,end_tick=b,warning_tick=None if not len(prior) else int(prior[-1]),lead_ticks=None if not len(prior) else int(a-prior[-1]),peak_rad=float(x['ex'][a:b,j].max())))
   for a,b in blocks(warn[:,j]):
    if not any(k==j and a<t<=b+10 for k,t in onsets):unmatched+=1
  out.append(dict(run=r['run'],layout=r['layout'],diagnostic_events=len(events),warned_events=sum(e['warning_tick'] is not None for e in events),unmatched_warning_episodes=unmatched,events=events))
 summary=dict(layouts=len(out),events=sum(v['diagnostic_events'] for v in out),warned_events=sum(v['warned_events'] for v in out),unmatched_warning_episodes=sum(v['unmatched_warning_episodes'] for v in out),rows=out,scope='early-warning audit only; no candidate or simulation effect; any unobserved physics crossing remains unresolved')
 write(SP/'joint_forecast_probe.json',summary);print({k:v for k,v in summary.items() if k!='rows'})
if __name__=='__main__':main()
