"""Offline audit of declared object-feedback streams; no truth reaches a policy."""
import numpy as np
from b2d.lab.core import read,write,LAB
from b2d.lab.reach27.geometry import events
from .state import SP,mutex
from .signals import extract
from .research_loop import merge_records
from .problems import select_problem

def find(run,episode,stream='golf_lateral_prospective',object_index=1,error_m=.05):
 if not (run/'policy.log').exists():return []
 source=[e for e in events(run,episode) if e['skill_event']==stream and e.get('command_changed') and e.get('center_m') is not None]
 if not source:return []
 x,m=extract(run,episode);bad=[]
 for e in source:
  t=e['tick'];error=float(np.linalg.norm(np.asarray(e['center_m'])-x['C'][t,object_index]))
  if error>error_m:bad.append(dict(tick=t,error_mm=error*1000,age_ticks=e.get('observation_age_ticks')))
 if not bad:return []
 return [dict(kind='wrong_target_feedback',first_tick=bad[0]['tick'],source_stream=stream,target_object_index=object_index,affected_frames=len(bad),peak_error_mm=max(v['error_mm'] for v in bad),earliest_decision='admit_optional_visual_feedback',scope='offline intended-object label on an actually modified reference; not contact-force or causal delivery attribution',examples=bad[:3])]

def main():
 rows=[]
 for block in read(SP/'S009_locked_blocks.json')['blocks']:
  for cid in block:
   c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];rows.append(dict(run=r.name,layout=c['episodes'][0],card=cid,events=find(r,c['episodes'][0])))
 write(SP/'optional_feedback_counterexamples.json',dict(records=rows,scope='all20lockedS009outcomes; fixed registered feedback-stream identity, no named layout/tick conditions'))
 with mutex():
  merged=merge_records(read(SP/'problem_evidence.json'),rows);write(SP/'problem_evidence.json',merged);write(SP/'latest_problem_ranking.json',select_problem(merged))
 print([(r['card'],e['first_tick'],round(e['peak_error_mm'],1)) for r in rows for e in r['events']])
if __name__=='__main__':main()
