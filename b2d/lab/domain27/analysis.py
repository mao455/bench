"""Independent run review. Legal preaction logs and outcomes remain separate."""
import csv,io
import numpy as np
from b2d.lab.core import *
from b2d.lab.solve27.comparison import full_native
SP=study_path('domain27')
def policy_rows(run):
 rows=[];events=[]
 for line in (run/'policy.log').read_text(errors='replace').splitlines():
  if not line.startswith('{'):continue
  try:r=json.loads(line)
  except ValueError:continue
  if 'domain_tick' in r:rows.append(r)
  if 'domain_event' in r:events.append(r)
 return rows,events

def review(run):
 run=Path(run);m=read(run/'manifest.json');status=read(run/'status.json');trace,events=policy_rows(run);out=[]
 # Reset occurs in the policy trace; split by decreasing tick when batched.
 traces=[];cur=[]
 for r in trace:
  if cur and r['domain_tick']<=cur[-1]['domain_tick']:traces.append(cur);cur=[]
  cur.append(r)
 if cur:traces.append(cur)
 audit=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {'episodes':[]}
 for idx,e in enumerate(audit['episodes']):
  rr=traces[idx] if idx<len(traces) else [];ev=e['strict_audit'].get('events',[]);first=ev[0] if ev else {};branches=[r for r in rr if r.get('branch')];branch=branches[0]['branch'] if branches else None
  G=first.get('first_stable_start') is not None and first['first_stable_start']+9<360
  handoff=G and first.get('last_10_good') is True
  delta=[float(np.max(np.abs(np.array(r['command'])-np.array(r['bounded_reference'])))) for r in rr]
  independent=[r for r in rr if r.get('control_delta_vs_A',0)>1e-5]
  q=np.array([r['q'] for r in rr]);cmd=np.array([r['command'] for r in rr]);raw=np.array([r['raw'] for r in rr]);bounded=np.array([r['bounded_reference'] for r in rr])
  visible=[r for r in rr if r['visible']];full=full_native(e['source_metrics'],m['plan'])
  row={'run':m['id'],'candidate':Path(m['candidate']).name,'snapshot':m['source_hash'],'split':m['split'],'episode':e['episode'],'layout_fingerprint':e['layout_fingerprint'],'full_valid':full,'queries':e['policy_queries'],'native':e['native_success'],'strict':e['strict_status'],'joint_success':bool(e['native_success'] and e['strict_status']=='pass'),'first_stable':first.get('first_stable_start'),'G360':G,'G360_and_retained':handoff,'final_first_retained':first.get('last_10_good'),'stage_reached':first.get('first_above_20mm') is not None,'stages':ev,'changed_steps':sum(d>1e-5 for d in delta),'independent_steps':len(independent),'first_changed':next((r['domain_tick'] for r,d in zip(rr,delta) if d>1e-5),None),'first_independent':independent[0]['domain_tick'] if independent else None,'visible_steps':len(visible),'branch':branch,'events':events,'bounds_projection_steps':int(np.sum(np.max(np.abs(raw-bounded),axis=1)>1e-6)) if len(rr) else None,'command_continuity_max_rad':float(np.max(abs(np.diff(cmd,axis=0)))) if len(rr)>1 else None,'q_command_p95_rad':float(np.percentile(abs(q-cmd),95)) if len(rr) else None,'seconds':status.get('wall_seconds'),'videos':status.get('videos',[]),'source':'independent evaluator after run; preaction logs do not read these outcomes'}
  out.append(row)
 write(run/'audit/domain_review.json',{'rows':out});return out

def pair(a,b):
 pa=LAB/'runs'/a['run'];pb=LAB/'runs'/b['run'];ra,_=policy_rows(pa);rb,_=policy_rows(pb)
 # Single-episode paired runs for prefix comparisons. Multi-episode handled via decision episode IDs below.
 da=[r for r in lines(pa/'audit/decisions.jsonl') if r.get('episode')==a['episode'] and r.get('command')=='get_action_chunk'];db=[r for r in lines(pb/'audit/decisions.jsonl') if r.get('episode')==b['episode'] and r.get('command')=='get_action_chunk']
 bt=b['first_independent'] or b['first_changed'] or a['first_changed'];n=min(len(da),len(db),max(0,(bt or 1)-1))
 qerr=actionerr=None;rgb_equal=None
 if n:
  qerr=float(np.max(np.abs(np.array([r['q'] for r in da[:n]])-np.array([r['q'] for r in db[:n]]))))
  actionerr=float(np.max(np.abs(np.array([r['action'] for r in da[:n]])-np.array([r['action'] for r in db[:n]]))))
  rgb_equal=sum(all(x['cameras'][k]['sha256']==y['cameras'][k]['sha256'] for k in x['cameras']) for x,y in zip(da[:n],db[:n]))
 outcome='both_success' if a['joint_success'] and b['joint_success'] else 'A_only' if a['joint_success'] else 'B_only' if b['joint_success'] else 'both_failure'
 g='both_success' if a['G360'] and b['G360'] else 'A_only' if a['G360'] else 'B_only' if b['G360'] else 'both_failure'
 return {'episode':a['episode'],'split':a['split'],'A':a['candidate'],'B':b['candidate'],'run_A':a['run'],'run_B':b['run'],'same_layout':a['layout_fingerprint']==b['layout_fingerprint'],'full_valid':a['full_valid'] and b['full_valid'],'outcome':outcome,'G360_outcome':g,'independent_intervention_steps':b['independent_steps'],'branch':b['branch'],'prefix':{'samples':n,'max_q_error_rad':qerr,'max_action_error_rad':actionerr,'identical_rgb_frames':rgb_equal,'compatible':None if n==0 else qerr<.03 and actionerr<.03,'tolerance_rad':.03,'limitation':'RGB rendering is not bitwise deterministic; incompatible prefix cannot establish same-history causal effect'}}

def build():
 rows=[]
 for r in entities('run'):
  if r['metadata'].get('study')=='domain27' and r['state'] in ('completed','failed'):rows+=review(r['path'])
 pairs=[]
 for a in rows:
  for b in rows:
   if ((a['candidate'] in ('act','enclosure_A','associated_A','native_A') and b['candidate'] not in ('act',a['candidate'])) or (a['candidate']=='associated_B' and b['candidate']=='verification_B')) and (a['episode'],a['split'])==(b['episode'],b['split']):pairs.append(pair(a,b))
 write(SP/'comparison.json',{'rows':rows,'pairs':pairs,'unit':'unique layout within candidate content hash and split; repeat edges not independent'})
 keys=['run','candidate','snapshot','split','episode','full_valid','native','strict','joint_success','G360','G360_and_retained','first_stable','changed_steps','independent_steps','first_changed','first_independent','visible_steps','seconds']
 with (SP/'episodes.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:r[k] for k in keys} for r in rows)
 with (SP/'pairs.csv').open('w') as f:
  keys=['episode','split','A','B','run_A','run_B','same_layout','full_valid','outcome','G360_outcome','independent_intervention_steps'];w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:r[k] for k in keys} for r in pairs)
 return {'runs':len(rows),'pairs':len(pairs),'latest':rows[-1] if rows else None}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
