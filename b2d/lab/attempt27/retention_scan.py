"""Initial stable entry, terminal stability and spatial exit are distinct facts."""
from b2d.lab.core import LAB,read,write,sha
from .state import SP,mutex
from .research_loop import merge_records
from .problems import select_problem

def stage_events(stages,n,status):
 out=[]
 for obj,stage in enumerate(stages):
  first=stage.get('first_stable_start')
  if first is None or stage.get('last_10_good') is not False:continue
  exits=[t for t in stage.get('exits',[]) if isinstance(t,int) and t>first+9]
  out.append(dict(kind='retention_not_confirmed',object=obj,first_tick=None,confirmation_tick=n-1,failure_tick_interval=[max(0,n-10),n-1],initial_stable_tick=first,spatial_exits_after_delivery=exits,no_spatial_exit_after_delivery=not exits,terminal_nonspatial_condition_failed_without_exit=not exits,physical_ball_lost_at_end='unknown' if exits else False,lost_delivery=status=='fail',strict_status=status,scope='original unchanged strict predicate; initial entry is not terminal stability; missing stable confirmation is not a count of balls outside the container'))
 return out

def find(run,episode):
 p=run/'audit/summary.json'
 if not p.exists():return []
 d=next((e for e in read(p).get('episodes',[]) if e['episode']==episode),None)
 if d is None:return []
 strict=d.get('strict_audit',{});return stage_events(strict.get('events',[]),strict.get('n',d.get('policy_queries',0)),d.get('strict_status','unknown'))

def main():
 source=read(SP/'problem_evidence.json');rows=[];missing=[];available=0
 for row in source:
  if row.get('layout') is None:continue
  r=LAB/'runs'/row['run'];audit=r/'audit/summary.json';record=next((e for e in read(audit).get('episodes',[]) if e.get('episode')==row['layout']),{}) if audit.exists() else {}
  if record.get('strict_audit',{}).get('events'):available+=1
  else:missing.append(dict(run=row['run'],layout=row['layout']))
  ev=find(r,row['layout'])
  rows.append(dict(run=row['run'],layout=row['layout'],events=ev))
 report=dict(records_scanned=len(rows),available_strict_audits=available,missing_strict_audits=missing,records_with_terminal_confirmation_gap=sum(bool(r['events']) for r in rows),without_spatial_exit=sum(e['no_spatial_exit_after_delivery'] for r in rows for e in r['events']),records=[r for r in rows if r['events']],scope='every current evidence record with original strict audit; no changes to native or strict scores; unknown retained')
 write(SP/'terminal_retention_gap_scan.json',report)
 with mutex():
  merged=merge_records(read(SP/'problem_evidence.json'),rows);write(SP/'problem_evidence.json',merged);write(SP/'latest_problem_ranking.json',select_problem(merged))
 print({k:v for k,v in report.items() if k!='records'})
if __name__=='__main__':main()
