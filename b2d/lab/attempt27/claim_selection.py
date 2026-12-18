"""Counterexamples to local-success => handoff; independent of object/card numbers."""
from .problems import select_problem

def transport_claim(records,version):
 relevant=[r for r in records if r.get('version') and r['version'].rstrip('/').split('/')[-1]==version]
 contradictions=[]
 for r in relevant:
  if not r.get('complete'):continue
  for stage in r.get('stages',[]):
   obj=stage['object'];lift=any(a['object_index']==obj and a['controlled_lift_screen'] for a in r.get('segmentation',{}).get('rows',[]))
   if lift and stage.get('strict_delivery_tick') is None:contradictions.append(dict(run=r['run'],object=obj,kind='lift_without_delivery'))
 return dict(eligible_as_transport_completion=not contradictions,contradictions=contradictions,next_experiment='verify_possession_and_transport_entry' if contradictions else 'local_lift_comparison_still_unresolved',not_deployment_qualification=True)
