"""Paired development evidence; stages never masquerade as whole-task successes."""
from b2d.lab.core import *
def prefix(e):
 events=e.get('strict_audit',{}).get('events',[]);prev=-1;count=0
 for v in events:
  tick=v.get('first_stable_start')
  if tick is None or tick<=prev or not v.get('last_10_good'):break
  prev=tick;count+=1
 return count

def build():
 sp=study_path('solve27');rows=[]
 for r in entities('run'):
  if r['metadata'].get('study')!='solve27' or r['state']!='completed':continue
  path=Path(r['path']);m=read(path/'manifest.json');a=read(path/'audit/summary.json');policy=m['candidate'] if m['candidate']=='act' else Path(m['candidate']).name
  for e in a['episodes']:rows.append({'run':r['id'],'policy':policy,'manifest':m,'episode':e})
 pairs=[]
 for old in rows:
  if old['policy']!='act':continue
  for new in rows:
   if new['policy']=='act':continue
   a,b=old['episode'],new['episode'];ma,mb=old['manifest'],new['manifest']
   if a['episode']!=b['episode'] or ma['split']!=mb['split']:continue
   same=(a['layout_fingerprint']==b['layout_fingerprint'] and ma['plan']['policy_steps']==mb['plan']['policy_steps'] and ma['plan']['channel']==mb['plan']['channel'] and ma.get('stress')==mb.get('stress'))
   pairs.append({'old_run':old['run'],'new_run':new['run'],'candidate':new['policy'],'episode':a['episode'],'split':ma['split'],'matched':same,'planned_horizon':[ma['plan']['policy_steps'],mb['plan']['policy_steps']],'actual_queries':[a['policy_queries'],b['policy_queries']],'physics_steps':[a['physics_steps'],b['physics_steps']],'native':[a['native_success'],b['native_success']],'strict':[a['strict_status'],b['strict_status']],'retained_ordered_prefix':[prefix(a),prefix(b)],'candidate_snapshot':mb['source_hash'],'layout_fingerprint':a['layout_fingerprint'],'full_task_comparison':same and ma['plan']['policy_steps']==1190,'note':'Different actual duration allowed only for native normal early success; no failed/incomplete attempts in success denominator'})
 summary={}
 for version in sorted({x['candidate'] for x in pairs}):
  relevant=[x for x in pairs if x['candidate']==version and x['full_task_comparison']];table={'both_success':0,'old_only':0,'new_only':0,'both_failure':0};stage={'old_only':0,'new_only':0,'both_retained':0,'neither':0}
  for x in relevant:
   a,b=x['native'];table['both_success' if a and b else 'old_only' if a else 'new_only' if b else 'both_failure']+=1
   a,b=[n>=1 for n in x['retained_ordered_prefix']];stage['both_retained' if a and b else 'old_only' if a else 'new_only' if b else 'neither']+=1
  summary[version]={'full_pairs':len(relevant),'native_full_table':table,'first_ball_retention_table':stage,'whole_task_recovery':table['new_only']/(table['new_only']+table['both_failure']) if table['new_only']+table['both_failure'] else None,'whole_task_regression':table['old_only']/(table['old_only']+table['both_success']) if table['old_only']+table['both_success'] else None}
 scoped={}
 for scope in ('development','validation'):
  scoped[scope]={}
  for version in sorted({x['candidate'] for x in pairs}):
   rr=[x for x in pairs if x['candidate']==version and x['full_task_comparison'] and ((x['split']=='validation')==(scope=='validation'))]
   if not rr:continue
   scoped[scope][version]={'pair_edges':len(rr),'unique_layouts':len({x['episode'] for x in rr}),'repeat_edges':len(rr)-len({x['episode'] for x in rr}),'native_successes':[sum(x['native'][i] for x in rr) for i in range(2)],'strict_passes':[sum(x['strict'][i]=='pass' for x in rr) for i in range(2)],'first_ball_retained':[sum(x['retained_ordered_prefix'][i]>=1 for x in rr) for i in range(2)],'note':'edges include repeat trials; unique layouts reported separately'}
 result={'scoped_summary':scoped,'generated':time.time(),'summary':summary,'pairs':pairs,'selection':'sequential development; no active boundary selection','LLM_claim':None,'real_robot_claim':None};write(sp/'comparison.json',result);return summary
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
