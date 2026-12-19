"""Offline automatic post-harvest scanning of a fixed registered batch."""
import sys,time
from b2d.lab.core import LAB,read,write,lines,append,sha,digest
from b2d.lab.reach27.geometry import Geometry
from .signals import SP
from .scan import analyze
from .problems import select_problem

def main(ids):
 G=Geometry();done=set();base=read(SP/'all_scan_radii_corrected.json')
 while len(done)<len(ids):
  scored={r['card_id']:r for r in lines(SP/'results.jsonl')};new=[]
  for cid in ids:
   if cid in done or cid not in scored:continue
   c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id']
   if not r.exists():row=dict(run=c['run_id'],layout=c['episodes'][0],card=cid,status='canceled',events=[])
   else:
    try:row=analyze(r,c['episodes'][0],G)
    except Exception as e:row=dict(run=c['run_id'],layout=c['episodes'][0],card=cid,status='unknown',error=repr(e),events=[])
   row['card']=cid
   if 'stages' in row:
    from .signals import extract
    from .stall import detect,ineffective_motion
    import numpy as np
    x,m=extract(r,c['episodes'][0],G);remaining=np.ones((m['n'],len(row['stages'])),bool)
    for st in row['stages']:
     if st['strict_delivery_tick'] is not None:remaining[st['strict_delivery_tick']:,st['object']]=False
    row['events']+=detect(x['q'],x['C'],remaining.any(1))+ineffective_motion(x['q'],x['C'],x['palm'][:,:,:3,3],remaining)
    from .attempt_attribution import audit as attribution
    attributed=attribution(x,m,[st['strict_delivery_tick'] for st in row['stages']]);row['physical_attribution']=attributed
    row['events']=[e for e in row['events'] if e['kind']!='repeated_encirclement']
    for st in attributed['stages']:
     lo,hi=st['attempt_count_interval'];o=st['object']
     entries=[a for a in attributed['rows'] if a['object_index']==o and (a['countable'] or a['uncertain'])]
     if hi>1 and entries:row['events'].append(dict(kind='repeated_encirclement',object=o,count=None if lo!=hi else lo,count_interval=[lo,hi],first_tick=entries[0]['start'],delivery_tick=st['delivery_tick'],lost_delivery=st['delivery_tick'] is None,scope='physical screen excluding incidental proximity and post-delivery interactions'))
   if c['option']=='preparation_exit_v1' and (r/'policy.log').exists():
    import subprocess
    proof=subprocess.run([sys.executable,'-m','b2d.lab.attempt27.preparation_replay',cid],capture_output=True,text=True)
    write(SP/f'{cid}_preparation_attribution_process.json',dict(exit_code=proof.returncode,stdout=proof.stdout,stderr=proof.stderr))
   if c['option']=='phase_reference_v1' and (r/'policy.log').exists():
    import subprocess
    proof=subprocess.run([sys.executable,'-m','b2d.lab.attempt27.phase_actual_attribution',cid],capture_output=True,text=True)
    write(SP/f'{cid}_phase_attribution_process.json',dict(exit_code=proof.returncode,stdout=proof.stdout,stderr=proof.stderr))
   if c['option']=='golf_overlay_ablation_v1' and (r/'policy.log').exists():
    import subprocess
    proof=subprocess.run([sys.executable,'-m','b2d.lab.attempt27.golf_ablation_actual',cid],capture_output=True,text=True)
    write(SP/f'{cid}_golf_attribution_process.json',dict(exit_code=proof.returncode,stdout=proof.stdout,stderr=proof.stderr))
   if (r/'policy.log').exists():
    from .support_expiration_scan import find as expiration_events
    row['events']+=expiration_events(r,c['episodes'][0])
    from .acquisition_scan import find as acquisition_events
    row['events']+=acquisition_events(r,c['episodes'][0])
    from .preshape_stall_scan import find as preparation_events
    row['events']+=preparation_events(r,c['episodes'][0])
   if (r/'policy.log').exists():
    from .optional_feedback_scan import find as feedback_events
    row['events']+=feedback_events(r,c['episodes'][0])
   from .retention_scan import find as retention_events
   row['events']+=retention_events(r,c['episodes'][0])
   from .execution_gap_scan import find as measured_geometry_events
   row['events']+=measured_geometry_events(r,c['episodes'][0])
   write(SP/'new_scans'/f'{cid}.json',row);done.add(cid);new.append(row)
   if cid in (read(SP/'blind_review_cards.json').get('cards',[]) if (SP/'blind_review_cards.json').exists() else []):
    dest=SP/'blind_rankings'/f'{cid}.json'
    if not dest.exists():write(dest,dict(video_reviewed_before_freeze=False,record_sha256=sha(SP/'new_scans'/f'{cid}.json'),ranking=select_problem([row]),unalerted_review_ticks=list(range(50,row.get('n',0),100))))
   print(cid,[(e['kind'],e.get('first_tick')) for e in row['events']],flush=True)
  if new:
   from .research_loop import merge_records,completed_batches
   from .state import mutex
   with mutex():
    records=merge_records(base,read(SP/'problem_evidence.json'),new)
    write(SP/'problem_evidence.json',records);write(SP/'latest_problem_ranking.json',select_problem(records));completed_batches()
  if len(done)<len(ids):time.sleep(20)
if __name__=='__main__':main(sys.argv[1:])
