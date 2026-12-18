"""Discover guard withdrawal at observation expiry, independent of named cases."""
from b2d.lab.core import LAB,read,write,lines
from b2d.lab.reach27.geometry import events
from .state import SP,mutex

def find(run,episode):
 rows=[e for e in events(run,episode) if e['skill_event']=='attempt27_surface_contract'];out=[]
 for previous,current in zip(rows,rows[1:]):
  if current['tick']!=previous['tick']+1:continue
  if not(previous.get('post_protection_allow') is True and previous.get('changed') is True and previous.get('plane_age_ticks')==10):continue
  if current.get('plane_age_ticks')!=11 or current.get('observation_sufficient') is not False or min(current.get('margin_m',[0]))>=0:continue
  out.append(dict(kind='support_guard_expired_with_unsafe_proposal',first_tick=current['tick'],last_guarded_tick=previous['tick'],previous_final_clearance_m=previous.get('final_clearance_m'),current_nominal_margin_m=current.get('margin_m'),observed_model_spread_m=current.get('plane_spread_m'),reason='accepted protective correction removed only when current model age crossed freshness boundary',earliest_decision='model_validity_to_final_command',physical_effect='requires measured continuation review, not assumed from decision'))
 return out

def choose(records):
 cases=[dict(run=r['run'],layout=r.get('layout'),event=e) for r in records for e in r.get('events',[]) if e['kind']=='support_guard_expired_with_unsafe_proposal']
 return dict(next_method='static_support_model_validity' if cases else 'joint_setpoint_reserve',counterexamples=cases,scope='experiment choice from recorded decision events, not a controller lookup by case')

def main():
 additions=[]
 for c in lines(SP/'experiments.jsonl'):
  r=LAB/'runs'/c['run_id']
  if not (r/'policy.log').exists():continue
  found=find(r,c['episodes'][0])
  if found:additions.append(dict(run=c['run_id'],layout=c['episodes'][0],events=found))
 from .research_loop import merge_records
 with mutex():
  old=read(SP/'problem_evidence.json');merged=merge_records(old,additions);write(SP/'problem_evidence.json',merged)
 with_cases=choose(merged);without=choose([dict(r,events=[e for e in r.get('events',[]) if e['kind']!='support_guard_expired_with_unsafe_proposal']) for r in merged]);write(SP/'support_expiration_choice.json',dict(with_real_counterexamples=with_cases,without_real_counterexamples=without,choice_changed=with_cases['next_method']!=without['next_method'],scope='only actual event removal/addition; all other evidence preserved'));write(SP/'support_expiration_scan.json',dict(records=additions));print('expiry counterexamples',[(r['layout'],[e['first_tick'] for e in r['events']]) for r in additions])
if __name__=='__main__':main()
