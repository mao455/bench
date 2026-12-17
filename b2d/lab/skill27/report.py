"""Read-only aggregation of original runs, version-specific outcomes and evidence."""
from b2d.lab.core import *
from .state import SP,budget_check
import csv,collections,numpy as np

def events(run):
    out=[]
    for line in (run/'policy.log').read_text(errors='replace').splitlines() if (run/'policy.log').exists() else []:
        if line.startswith('{'):
            try:
                r=json.loads(line)
                if 'skill_event' in r:out.append(r)
            except json.JSONDecodeError:pass
    return out

def split_events(records):
    groups=[[]];previous=-1
    for r in records:
        tick=r.get('tick',0)
        if tick<previous:groups.append([])
        groups[-1].append(r);previous=tick
    return groups

def build():
    cards={c['id']:c for c in lines(SP/'experiments.jsonl')};rows=[];videos=[]
    for result in lines(SP/'results.jsonl'):
        run=LAB/'runs'/result['run_id'];c=cards[result['card_id']];summary=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {};ev=events(run);de=[r for r in ev if r['skill_event']=='decision'];phases=list(dict.fromkeys(r['mode'] for r in ev));status=read(run/'status.json')
        q1={r['episode']:r for r in read(run/'audit/q1.json')} if (run/'audit/q1.json').exists() else {}
        groups=split_events(ev)
        for index,ep in enumerate(c['episodes']):
            episode_events=groups[index] if index<len(groups) else []
            de=[r for r in episode_events if r['skill_event']=='decision'];phases=list(dict.fromkeys(r['mode'] for r in episode_events))
            e=next((v for v in summary.get('episodes',[]) if v['episode']==ep),{});a=q1.get(ep,e.get('prefix',{}));tri=e.get('strict_audit',{}).get('events',[])
            row=dict(card=c['id'],run=run.name,split=c['split'],episode=ep,version=Path(c['candidate']).name if c['candidate'] else 'P0',candidate_hash=c['candidate_hash'],steps=c['steps'],state=status['state'],G360=a.get('G360'),Q1=a.get('Q1','unknown'),Q1_reason=a.get('reason','missing'),full_native=e.get('native_success') if e.get('full_budget') else 'not_evaluated',full_strict=e.get('strict_success') if e.get('full_budget') else 'not_evaluated',phases=';'.join(phases),changed_decisions=sum(r.get('actual_delta_rad',0)>1e-5 for r in de),visible_decisions=sum(r.get('visible',False) for r in de),first_ball_peak_mm=tri[0]['peak_dz_mm'] if tri else None,first_ball_stable_tick=tri[0]['first_stable_start'] if tri else None,wall_seconds=status.get('wall_seconds'),source_hash=read(run/'manifest.json')['source_hash'])
            rows.append(row)
            for v in (run/'videos').rglob(f'*{ep:06d}.mp4'):videos.append(dict(run=run.name,candidate=row['version'],episode=ep,path=str(v),source='original execution; multi-camera montage',camera='cam_overhead and wrist/stereo per original converter',key_events=[{k:r[k] for k in ('tick','seconds','mode','next_mode') if k in r} for r in episode_events if r['skill_event']=='transition']))
    if rows:
        with (SP/'episodes.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    write(SP/'video_index.json',videos);write(SP/'report.json',dict(episodes=rows,budget=budget_check('skill27','paired',0,0)))
    text='# skill27 研究报告\n\n当前目标：第一球稳定交付，未过两批考核不得推进。Q1独立审计使用保守名义碰撞几何代理，未知不通过。完整四球成绩只在1190拍或原生完整早停时评估。\n\n## 原始分子与分母\n\n|版本|独立布局|尝试|G360通过/尝试|Q1通过/尝试|未知/未评估|\n|---|---:|---:|---:|---:|---:|\n'
    by=collections.defaultdict(list)
    for r in rows:by[(r['version'],r['candidate_hash'])].append(r)
    for (v,h),rr in by.items():text+=f"|{v} {h[:8]}|{len(set(r['episode'] for r in rr))}|{len(rr)}|{sum(r['G360'] is True for r in rr)}/{len(rr)}|{sum(r['Q1']=='pass' for r in rr)}/{len(rr)}|{sum(r['Q1'] in ('unknown','not_evaluated') for r in rr)}|\n"
    text+='\n重复A/A为重复尝试，不增加独立布局分母。详见[逐局表](episodes.csv)、[实验卡](EXPERIMENTS.md)、[方法树](METHOD_TREE.md)、[录像索引](video_index.json)、[当前行动](NOW.md)。\n\n## 最新首故障与动作\n\n'
    st=read(SP/'state.json');text+=st['counterexample']+'\n\n下一步：'+st['next_action']+'\n'
    (SP/'REPORT.md').write_text(text);return rows
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
