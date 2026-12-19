"""Offline audit of declared object-feedback streams; no truth reaches a policy."""
import numpy as np
from b2d.lab.core import read,write,LAB,lines,sha
from b2d.lab.reach27.geometry import events
from .state import SP,mutex
from .signals import extract
from .research_loop import merge_records
from .problems import select_problem

def planar_error(estimated,actual):
 return float(np.linalg.norm((np.asarray(estimated)-np.asarray(actual))[:2]))

def find(run,episode,stream='golf_lateral_prospective',object_index=1,error_m=.05):
 if not (run/'policy.log').exists():return []
 source=[e for e in events(run,episode) if e['skill_event']==stream and e.get('command_changed') and e.get('center_m') is not None]
 if not source:return []
 x,m=extract(run,episode);bad=[]
 for e in source:
  t=e['tick'];error=planar_error(e['center_m'],x['C'][t,object_index])
  if error>error_m:bad.append(dict(tick=t,error_mm=error*1000,age_ticks=e.get('observation_age_ticks')))
 if not bad:return []
 return [dict(kind='wrong_target_feedback',first_tick=bad[0]['tick'],source_stream=stream,target_object_index=object_index,affected_frames=len(bad),peak_error_mm=max(v['error_mm'] for v in bad),earliest_decision='admit_optional_visual_feedback',error_space='planar_xy',scope='offline currentXYdifference for an actually modified planar reference; stale history, motion and model error remain distinct; not identity, contact-force or causal delivery proof',examples=bad[:3])]

def main():
 rows=[]
 blocks=read(SP/'S009_locked_blocks.json')['blocks']+[[r['card_id'] for r in lines(SP/'results.jsonl') if r.get('selection')=='S013']]
 for block in blocks:
  for cid in block:
   c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];rows.append(dict(run=r.name,layout=c['episodes'][0],card=cid,events=find(r,c['episodes'][0])))
 write(SP/'optional_feedback_counterexamples_xy.json',dict(records=rows,scope='all20lockedS009outcomes plus completed S013; XYerror is the controlled dimension; no named layout/tick conditions'))
 with mutex():
  source=read(SP/'problem_evidence.json');before=sha(SP/'problem_evidence.json')
  for record in source:record['events']=[e for e in record.get('events',[]) if e.get('kind')!='wrong_target_feedback']
  merged=merge_records(source,rows);write(SP/'problem_evidence.json',merged);write(SP/'latest_problem_ranking.json',select_problem(merged))
 write(SP/'optional_feedback_metric_correction.json',dict(previous_evidence_sha256=before,frozen_initial_counterexample_sha256=sha(SP/'optional_feedback_counterexamples.json'),corrected_sha256=sha(SP/'optional_feedback_counterexamples_xy.json'),reason='Optional reference usesXYonly; fullXYZnorm must not flag purely vertical differences. Original selection and source receipt preserved. Current active event view supersedes the3Dlabels. Six S009layouts remain affected; two A048frames cease to exceed50mm.',identity_cause_not_established=True))
 print([(r['card'],e['first_tick'],round(e['peak_error_mm'],1)) for r in rows for e in r['events']])
if __name__=='__main__':main()
