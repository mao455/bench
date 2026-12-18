"""Separate physical interaction, sequential readiness and outcome denominators."""
from collections import Counter,defaultdict
from pathlib import Path
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP

def main():
 original=read(SP/'all_scan_radii_corrected.json');groups=defaultdict(list);versions=defaultdict(list)
 for r in original:
  p=SP/'attempt_attributions'/f'{r["run"]}_{r.get("layout")}.json';a=read(p) if p.exists() else dict(stages=[],rows=[],status='missing_analysis');row=dict(record=r,attribution=a);groups[r.get('study','unknown')].append(row);version=Path(r.get('version') or 'unknown').name;versions[(r.get('study','unknown'),version,r.get('complete'))].append(row)
 dest=PROJECT/'docs/research/attempt27/published';text=['# 历史阶段完整分母','','615条原记录，610条有HDF；完整、截断、故障及缺失分别保留。以下是物理分段筛查状态，不是经逐段视觉验证的首试成功率。顺序完成2/3/4球37/33/10次仅是choice27完整122局的顺序进度。','','“未到达”指前一对象未形成严格交付入口；该局仍可能发生乱序的物理接触，另列物理进入记录数。“未知”包括阈值扰动改变计数、遮挡/接触不明以及截断。','','|研究|球序|原记录|可用|独立布局|未到达|未尝试|一次成功筛查|多次成功筛查|始终失败|未知/截断|缺失|有物理进入|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'];machine=[]
 for study,rows in sorted(groups.items()):
  for obj in range(4):
   counts=Counter();physical=0;layouts=set();available=0
   for v in rows:
    a=v['attribution'];r=v['record'];st=a.get('stages',[])
    if not st:counts['missing']+=1;continue
    available+=1;layouts.add(r['layout']);counts[st[obj]['status']]+=1;physical+=any(z['object_index']==obj and (z.get('countable') or z.get('uncertain')) for z in a['rows'])
   unknown=sum(v for k,v in counts.items() if k not in ['not_reached','not_attempted','one_attempt_success','multiple_attempt_success','always_failed','missing']);values=[study,obj+1,len(rows),available,len(layouts),counts['not_reached'],counts['not_attempted'],counts['one_attempt_success'],counts['multiple_attempt_success'],counts['always_failed'],unknown,counts['missing'],physical];text.append('|'+'|'.join(map(str,values))+'|');machine.append(dict(study=study,object=obj,records=len(rows),available=available,independent_layouts=len(layouts),statuses=dict(counts),unknown=unknown,physical_interaction_present=physical))
 text+=['',f'来源SHA256：`{sha(SP/"all_scan_radii_corrected.json")}`。物理阈值、±20%扰动、每局区间及缺项留在本机`attempt_attributions/`；子段账在`event_ledgers/`。任何零报警都不代表该阶段已验证无问题。'];(dest/'STAGE_DENOMINATORS.md').write_text('\n'.join(text)+'\n')
 text=['# 历史版本、重复与截断分母','','同布局重复不独立；完整不等于成功。这里不拼接版本资格。','','|研究|版本|完成记录状态|记录数|独立布局|严格通过|','|---|---|---|---:|---:|---:|']
 for (study,version,complete),rows in sorted(versions.items(),key=lambda x:str(x[0])):
  text.append('|'+ '|'.join(map(str,[study,version,'完整' if complete is True else '截断' if complete is False else '缺失',len(rows),len({v['record'].get('layout') for v in rows}),sum(v['record'].get('strict')=='pass' for v in rows)]))+'|')
 (dest/'VERSION_DENOMINATORS.md').write_text('\n'.join(text)+'\n');write(SP/'stage_denominator_table.json',dict(rows=machine,scope='screening denominators only; sequential readiness and physical interaction are different fields'));print('denominator tables',len(machine),'stage groups',len(versions),'version/completion groups')
if __name__=='__main__':main()
