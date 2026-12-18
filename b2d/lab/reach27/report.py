"""Reproducible comparisons and compact local reports; never edits old evidence."""
import csv,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np,h5py
from b2d.lab.core import *
from .geometry import events
from .state import SP,budget,describe_admission

def interval(k,n):
    if not n:return None
    z=1.96;p=k/n;d=1+z*z/n;center=(p+z*z/(2*n))/d;r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [center-r,center+r]

def csv_write(path,rows):
    if not rows:return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w') as f:
        w=csv.DictWriter(f,keys);w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def pair(a,b):
    ra=LAB/'runs'/a['run'];rb=LAB/'runs'/b['run'];ep=a['episode'];ca=read(ra/'manifest.json');cb=read(rb/'manifest.json')
    with h5py.File(next((ra/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:qa=f['robot/qpos'][:];aa=f['action/commanded'][:]
    with h5py.File(next((rb/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:qb=f['robot/qpos'][:];ab=f['action/commanded'][:]
    la=read(ra/f'audit/layout_episode_{ep:06d}.json');lb=read(rb/f'audit/layout_episode_{ep:06d}.json')
    names=la['active_joint_names'];idx=[lb['active_joint_names'].index(n) for n in names];qb=qb[:,idx];ab=ab[:,idx];n=min(len(qa),len(qb));d=np.max(np.abs(qa[:n]-qb[:n]),axis=1)
    ea=events(ra,ep);eb=events(rb,ep)
    def fork(ev):return next((x['tick'] for x in ev if x['skill_event'] in ('approach_away_from_container','route_selected')),None)
    ta,tb=fork(ea),fork(eb);causal_branch='first_ball_approach'
    downstream=lambda ev:next((x['tick'] for x in ev if x['skill_event'] in ('prepare_ACT_handoff','handoff_to_ACT')),None)
    ha,hb=downstream(ea),downstream(eb)
    if ha is not None or hb is not None:
        ta,tb=ha,hb;causal_branch='after_admitted_first_ball'
        if ta is None:ta=400
        if tb is None:tb=400
    from .fork_evidence import intervention_ticks
    intervention=intervention_ticks(a.get('category'),ea,eb) if a.get('category')==b.get('category') else None
    if intervention is not None:
        ta,tb=intervention['tick_a'],intervention['tick_b'];causal_branch=intervention['branch']
    end=min(ta,tb)+1 if ta is not None and tb is not None else 1
    isaa=a['candidate_hash']==b['candidate_hash'];prefix=float(d[:end].max());timing=None if ta is None or tb is None else abs(ta-tb)
    da=[r for r in lines(ra/'audit/decisions.jsonl') if r['episode']==ep][:end];db=[r for r in lines(rb/'audit/decisions.jsonl') if r['episode']==ep][:end]
    camera_equal=sum(x.get('cameras')==y.get('cameras') for x,y in zip(da,db))
    from .review import retained_ordered_count
    def retained(row):
        if 'retained_ordered_stages' in row:return row['retained_ordered_stages']
        summary=read(LAB/'runs'/row['run']/'audit/summary.json');episode=next(e for e in summary['episodes'] if e['episode']==int(row['episode']))
        return retained_ordered_count(episode['strict_audit'].get('events',[]))
    retained_a,retained_b=retained(a),retained(b)
    qaok=a['Q1']=='pass';qbok=b['Q1']=='pass';ma=a['Q1_and_M'];mb=b['Q1_and_M']
    return dict(retained_A=retained_a,retained_B=retained_b,retained_difference_B_minus_A=retained_b-retained_a,full_native_A=a['full_native'],full_native_B=b['full_native'],full_strict_A=a['full_strict'],full_strict_B=b['full_strict'],episode=ep,A=a['version'],B=b['version'],run_A=a['run'],run_B=b['run'],AA=isaa,Q1_A=a['Q1'],Q1_B=b['Q1'],M_A=a['M'],M_B=b['M'],joint_A=ma,joint_B=mb,Q1_outcome='both_pass' if qaok and qbok else 'A_only' if qaok else 'B_only' if qbok else 'both_nonpass',joint_outcome='both_pass' if ma and mb else 'A_only' if ma else 'B_only' if mb else 'both_nonpass',prefix_max_rad=prefix,fork_A=ta,fork_B=tb,fork_difference_ticks=timing,prefix_tolerance_rad=.03,prefix_tolerance_ticks=2,prefix_matches=prefix<=.03 and timing is not None and timing<=2,exact_camera_history_equal=f'{camera_equal}/{min(len(da),len(db))}',first_measured_difference_over_003_tick=next((i for i,x in enumerate(d) if x>.03),None),full_max_measured_difference_rad=float(d.max()),full_max_command_difference_rad=float(np.max(np.abs(aa[:n]-ab[:n]))),causal_branch=causal_branch,causal_scope='layout-level; matching q/tick alone does not establish identical visual state')

def strict_status(row):
    if row['steps']!=1190:return 'not_evaluated'
    if row.get('full_strict_status'):return row['full_strict_status']
    p=LAB/'runs'/row['run']/'audit/summary.json'
    if not p.exists():return 'unknown'
    e=next((e for e in read(p).get('episodes',[]) if e['episode']==row['episode']),{})
    return e.get('strict_status','unknown')

def build():
    rows=lines(SP/'episodes.jsonl');csv_write(SP/'episodes.csv',rows);groups=defaultdict(list)
    for r in rows:groups[r['episode']].append(r)
    pairs=[]
    for ep,rs in groups.items():
        for a,b in zip(rs[::2],rs[1::2]):
            try:pairs.append(pair(a,b))
            except Exception as e:pairs.append(dict(episode=ep,error=repr(e)))
    for row in rows:
        card=read(SP/'cards'/f"{row['card_id']}.json")
        other_id=card.get('comparison_partner_card')
        if other_id:
            partner=next((r for r in rows if r['card_id']==other_id and r['episode']==row['episode']),None)
            if partner:
                try:pairs.append(dict(pair(partner,row),replacement_for_infrastructure_only=card.get('comparison_replaces'),retry_charged=True))
                except Exception as e:pairs.append(dict(episode=row['episode'],error=repr(e)))
    csv_write(SP/'pairs.csv',pairs);write(SP/'pairs.json',pairs)
    geom=[];videos=[]
    for p in (SP/'geometry').glob('*.json'):
        r=read(p);geom.append({k:v for k,v in r.items() if k not in ('frames','command_intersections')})
    csv_write(SP/'geometry.csv',geom)
    for r in rows:
        run=LAB/'runs'/r['run'];vi=run/'videos/index.json'
        for v in read(vi) if vi.exists() else []:
            if f"{r['episode']:06d}" in v.get('mp4',''):videos.append(dict(**v,episode=r['episode'],version=r['version'],Q1=r['Q1'],M=r['M'],release_tick=r['release_tick'],evidence='original recorded execution, not replay'))
    for r in read(SP/'legacy_inventory.json') if (SP/'legacy_inventory.json').exists() else []:
        run=LAB/'runs'/r['run'];vi=run/'videos/index.json';episode=int(r['episode']);gp=SP/'geometry'/f'{run.name}_{episode}.json';g=read(gp) if gp.exists() else {}
        for v in read(vi) if vi.exists() else []:
            if f'{episode:06d}' in v.get('mp4',''):videos.append(dict(**v,episode=episode,version=r['version'],Q1=r['Q1'],M=g.get('M','unknown'),source_group='legacy_read_only',first_stable_tick=r.get('first_ball_stable_tick'),original_source_index=str(vi.relative_to(PROJECT)),evidence='original historic execution; failure directory does not determine first-ball score'))
    write(SP/'video_index.json',videos)
    stats=[]
    for version in dict.fromkeys(r['version'] for r in rows):
        rs=[r for r in rows if r['version']==version];n=len(rs);new=[r for r in rs if r['category']!='AA_repeat'];stats.append(dict(version=version,attempts=n,layouts=len({r['episode'] for r in rs}),Q1=sum(r['Q1']=='pass' for r in rs),M=sum(r['M']=='pass' for r in rs),Q1_and_M=sum(r['Q1_and_M'] for r in rs),Q1_unknown=sum(r['Q1'] in ('unknown','not_evaluated') for r in rs),M_unknown=sum(r['M']=='unknown' for r in rs),intersection=sum(r['geometry']=='intersection' for r in rs),failure=dict(Counter(r['first_fault'] for r in rs if not r['Q1_and_M'])),descriptive_attempt_Wilson_Q1=interval(sum(r['Q1']=='pass' for r in rs),n)))
    cohorts=[]
    for version,category in dict.fromkeys((r['version'],r['category']) for r in rows):
        rs=[r for r in rows if r['version']==version and r['category']==category];n=len(rs)
        cohorts.append(dict(version=version,category=category,attempts=n,layouts=len({r['episode'] for r in rs}),Q1=sum(r['Q1']=='pass' for r in rs),Q1_and_M=sum(r['Q1_and_M'] for r in rs),M_unknown=sum(r['M']=='unknown' for r in rs),full_native=sum(r['full_native'] is True for r in rs),full_strict=sum(r['full_strict'] is True for r in rs),full_strict_unknown=sum(strict_status(r)=='unknown' for r in rs),max_ordered_stages=max((r.get('ordered_stages',0) for r in rs),default=0),Q1_Wilson=interval(sum(r['Q1']=='pass' for r in rs),n)))
    csv_write(SP/'cohorts.csv',cohorts)
    reviews=lines(SP/'reviews.jsonl');corrections={r['card_id']:r for r in lines(SP/'review_corrections.jsonl')}
    reviews=[dict(r,judgment=corrections[r['card_id']]['corrected_judgment']) if r['card_id'] in corrections else r for r in reviews]
    write(SP/'report.json',dict(stats=stats,cohorts=cohorts,pairs=pairs,budget=budget(),prediction_coverage=len(reviews),prediction_supported=sum(r['judgment']['verdict']=='supported' for r in reviews),prediction_refuted=sum(r['judgment']['verdict']=='refuted' for r in reviews),prediction_unknown=sum(r['judgment']['verdict']=='unknown' for r in reviews)))
    full=[r for r in rows if r['steps']==1190];native=sum(r['full_native'] is True for r in full);strict=sum(r['full_strict'] is True for r in full);strict_unknown=sum(strict_status(r)=='unknown' for r in full)
    text=['# reach27 实测报告（进行中）','',f'已执行完整预算开发尝试{len(full)}次，原生四球{native}次、独立严格四球{strict}次、严格证据未知{strict_unknown}次；这是不同版本的开发总账，不能作为单版泛化率。稳定整局准入尚未完成。','旧25局Q1原值保留18/25；几何23/25检出、2/25未检出、0未知。18个成功全部检出，M无通过；用户原录像局号未知。',describe_admission(read(SP/'first_ball_admission.json') if (SP/'first_ball_admission.json').exists() else None,rows)+'。首球成绩不代表四球。下表为全部尝试分母，开发/考核/复测分层见cohorts.csv，不能当未筛泛化率。','','|版本|尝试|布局|Q1|M|Q1且M|M未知|相交局|','|---|---:|---:|---:|---:|---:|---:|---:|']
    for s in stats:text.append('|'+ '|'.join(str(s[k]) for k in ('version','attempts','layouts','Q1','M','Q1_and_M','M_unknown','intersection'))+'|')
    text.extend(['','分类样本、逐局事件、区间与首故障见 [episodes.csv](episodes.csv)、[report.json](report.json)。配对见 [pairs.csv](pairs.csv)，不因q前缀一致声称图像历史完全一致。','首个完整成功及执行边界：[first_full_success.json](first_full_success.json)、[named_joint_limits_audit.json](named_joint_limits_audit.json)。原Q1/M不包含实测关节限位、同手内部几何或接触力认证；额外反例不改旧分数。','原始录像索引：[video_index.json](video_index.json)。几何与独立边线复核：[geometry.csv](geometry.csv)、[independent_overlap_review.json](independent_overlap_review.json)。','预算：[authorization.json](authorization.json)。恢复：`source scripts/activate.sh; python -m b2d.lab.reach27 resume`。继续reach27；未满足停止条件。'])
    (SP/'FINAL_REPORT.md').write_text('\n'.join(text)+'\n');return stats
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
