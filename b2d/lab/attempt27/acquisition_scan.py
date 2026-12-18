"""Discover an unconfirmed initial target that prevents renewed observation."""
from b2d.lab.core import LAB,read,write,lines
from b2d.lab.reach27.geometry import events
from .state import SP,mutex

def find(run,episode):
 decisions=[e for e in events(run,episode) if e['skill_event']=='decision'];out=[];first=None;last_visible=None
 for e in decisions:
  if e.get('mode')!='observe':
   first=last_visible=None;continue
  if first is None:first=e['tick']
  if e.get('visible'):last_visible=e['tick']
  if e['tick']-first>=60 and e.get('center') is not None and last_visible is not None and e['tick']-last_visible>=60:
   out.append(dict(kind='unconfirmed_acquisition_stale',first_tick=first,confirmation_tick=e['tick'],last_visible_tick=last_visible,center=e['center'],remaining_ticks=1190-e['tick'],earliest_decision='initial hypothesis still restricts search although confirmation was never established',lost_delivery=True,scope='controller evidence of stale unconfirmed target; alternate current detection and identity need independent audit'));break
 return out

def choose(records):
 cases=[dict(run=r['run'],layout=r.get('layout'),event=e) for r in records for e in r.get('events',[]) if e.get('kind')=='unconfirmed_acquisition_stale']
 return dict(next_method='rebuild_unconfirmed_initial_track' if cases else 'inspect_suffix_capture_and_support',counterexamples=cases,scope='real initial-acquisition counterexamples change subproblem choice; global compliance priority remains')

def main():
 archive=read(SP/'problem_evidence.json');new=[dict(run=c['run_id'],layout=c['episodes'][0]) for c in lines(SP/'experiments.jsonl') if c['id'] in {r['card_id'] for r in lines(SP/'results.jsonl')}];rows=[]
 # Physical scan nominates initial stalls; do not derive problems from case IDs.
 nominated={(r['run'],r.get('layout')) for r in archive+list(read(p) for p in (SP/'new_scans').glob('*.json')) if any(e.get('kind')=='stalled_with_remaining_work' and e.get('first_tick',1190)<100 for e in r.get('events',[]))}
 for run,ep in sorted(nominated):
  if ep is None:continue
  found=find(LAB/'runs'/run,ep)
  if found:rows.append(dict(run=run,layout=ep,events=found))
 from .research_loop import merge_records
 with mutex():
  merged=merge_records(read(SP/'problem_evidence.json'),rows);write(SP/'problem_evidence.json',merged)
 present=choose(merged);absent=choose([dict(r,events=[e for e in r.get('events',[]) if e.get('kind')!='unconfirmed_acquisition_stale']) for r in merged]);write(SP/'initial_acquisition_choice_test.json',dict(with_counterexamples=present,without_counterexamples=absent,choice_changed=present['next_method']!=absent['next_method']))
 write(SP/'initial_acquisition_stall_scan.json',dict(nominated=len(nominated),identified=len(rows),records=rows,scope='all available scans with initial physical stall; unconfirmed visual track, not task infeasibility'));print('nominated',len(nominated),'identified',len(rows),flush=True)
if __name__=='__main__':main()
