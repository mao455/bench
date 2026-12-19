"""Discover measured geometry failures independently of named objects or cases."""
from collections import Counter
from b2d.lab.core import LAB,read,write,sha
from .state import SP,mutex
from .research_loop import merge_records
from .problems import select_problem

def find(run,episode):
 path=SP/'geometry'/f'{run.name}_{episode}.json'
 if not path.exists():return []
 return geometry_events(read(path))

def geometry_events(data):
 bad=[f for f in data.get('frames',[]) if f.get('intersections')]
 if not bad:return []
 commands=data.get('command_intersections',[])
 return [dict(kind='measured_geometry_intersection',first_tick=bad[0]['tick'],frames=len(bad),first_pairs=bad[0]['intersections'],command_intersection_records=len(commands),command_endpoint_clear_is_insufficient=not bool(commands),definition_hash=data.get('definition_hash'),scope='measured20Hz q with nominal locked mesh geometry; not contact-force or continuous-physics proof')]

def main():
 rows=[];counts=Counter();uncommanded=[]
 for study in sorted((LAB/'studies').iterdir()):
  for path in sorted((study/'geometry').glob('*.json')):
   d=read(path)
   if not d.get('frames'):continue
   counts[study.name]+=1;ev=geometry_events(d)
   if not ev:continue
   run=d.get('run');episode=d.get('episode')
   if not run or episode is None:continue
   rows.append(dict(run=run,layout=episode,events=ev))
   if not d.get('command_intersections'):uncommanded.append(dict(study=study.name,run=run,layout=episode,first_tick=ev[0]['first_tick'],pairs=ev[0]['first_pairs']))
 report=dict(geometry_records_by_study=dict(counts),records_with_intersection=len(rows),without_command_intersection=uncommanded,scope='all existing geometry audit artifacts; missing geometry audits remain unassessed, definitions retained per record; no new simulator')
 write(SP/'measured_geometry_gap_scan.json',report)
 with mutex():
  source=read(SP/'problem_evidence.json');merged=merge_records(source,rows);write(SP/'problem_evidence.json',merged);write(SP/'latest_problem_ranking.json',select_problem(merged))
 print(report)
if __name__=='__main__':main()
