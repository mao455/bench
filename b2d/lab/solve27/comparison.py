"""Paired development evidence, separating native P0 from modifiable incumbent."""
from b2d.lab.core import *
from .report import full_native,retained_prefix

def prefix(e):
    return retained_prefix(e.get('strict_audit',{}).get('events',[]))

def pair_records(rows,reference):
    pairs=[]
    for old in rows:
        if old['policy']!=reference:continue
        for new in rows:
            if new['policy'] in ('act',reference):continue
            a,b=old['episode'],new['episode'];ma,mb=old['manifest'],new['manifest']
            if a['episode']!=b['episode'] or ma['split']!=mb['split']:continue
            same=(a['layout_fingerprint']==b['layout_fingerprint'] and ma['plan']['policy_steps']==mb['plan']['policy_steps'] and ma['plan']['channel']==mb['plan']['channel'] and ma.get('stress')==mb.get('stress'))
            valid=[full_native(e['source_metrics'],m['plan']) for e,m in ((a,ma),(b,mb))]
            pairs.append({'old_run':old['run'],'new_run':new['run'],'reference':reference,'candidate':new['policy'],'episode':a['episode'],'split':ma['split'],'matched':same,'valid_full':valid,'planned_horizon':[ma['plan']['policy_steps'],mb['plan']['policy_steps']],'actual_queries':[a['policy_queries'],b['policy_queries']],'physics_steps':[a['physics_steps'],b['physics_steps']],'native':[a['native_success'],b['native_success']],'strict':[a['strict_status'],b['strict_status']],'retained_ordered_prefix':[prefix(a),prefix(b)],'candidate_snapshot':mb['source_hash'],'layout_fingerprint':a['layout_fingerprint'],'full_task_comparison':same and all(valid),'note':'Original actual steps checked; native stable-success may stop inside final3-physics-step action. Seeded layout match does not imply identical rendered RGB history.'})
    return pairs

def summarize(pairs):
    summary={}
    for version in sorted({x['candidate'] for x in pairs}):
        relevant=[x for x in pairs if x['candidate']==version and x['full_task_comparison']]
        table={'both_success':0,'old_only':0,'new_only':0,'both_failure':0};stage={'old_only':0,'new_only':0,'both_retained':0,'neither':0}
        for x in relevant:
            a,b=x['native'];table['both_success' if a and b else 'old_only' if a else 'new_only' if b else 'both_failure']+=1
            a,b=[n>=1 for n in x['retained_ordered_prefix']];stage['both_retained' if a and b else 'old_only' if a else 'new_only' if b else 'neither']+=1
        unique=len({(x['split'],x['episode']) for x in relevant})
        summary[version]={'full_pairs':len(relevant),'unique_layouts':unique,'repeat_edges':len(relevant)-unique,'native_full_table':table,'first_ball_retention_table':stage,'whole_task_recovery':table['new_only']/(table['new_only']+table['both_failure']) if table['new_only']+table['both_failure'] else None,'whole_task_regression':table['old_only']/(table['old_only']+table['both_success']) if table['old_only']+table['both_success'] else None}
    return summary

def build():
    sp=study_path('solve27');rows=[]
    for r in entities('run'):
        if r['metadata'].get('study')!='solve27':continue
        path=Path(r['path'])
        if not (path/'audit/summary.json').exists():continue
        m=read(path/'manifest.json');a=read(path/'audit/summary.json');policy=m['candidate'] if m['candidate']=='act' else Path(m['candidate']).name
        for e in a['episodes']:rows.append({'run':r['id'],'policy':policy,'manifest':m,'episode':e})
    pairs=pair_records(rows,'act');incumbent=pair_records(rows,'feasible_act_v2')
    scoped={scope:summarize([x for x in pairs if (x['split']=='validation')==(scope=='validation')]) for scope in ('development','validation')}
    result={'generated':time.time(),'summary':summarize(pairs),'scoped_summary':scoped,'pairs':pairs,'incumbent_summary':summarize(incumbent),'incumbent_pairs':incumbent,'selection':'sequential development; no active boundary selection; validation freeze once only','LLM_claim':None,'real_robot_claim':None}
    write(sp/'comparison.json',result);return {'P0':result['summary'],'I':result['incumbent_summary']}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
