"""Scope-correct historical evidence summary; never changes historical artifacts."""
from b2d.lab.core import *
import numpy as np
SP=study_path('domain27')
def build():
 pairs=read(SP/'history_pairs.json');out=[];mask=[]
 for ep in (1307,1619,1609,1618):
  pair=next(p for p in pairs['development'] if p['episode']==ep)
  for side,key in [('P0','old_run'),('A','new_run')]:
   run=LAB/'runs'/pair[key];f=read(SP/'history'/f'{ep}_{side}'/'features.json');features=f['features'];events=[]
   for line in (run/'policy.log').read_text(errors='replace').splitlines():
    if not line.startswith('{'):continue
    try:z=json.loads(line)
    except:continue
    if 'sphere_enclosure' in z:events.append(z)
   visible=[v for v in features if v['center'] is not None];first=next((e for e in events if max(abs(np.array(e.get('delta_rad',[0]))))>1e-5),None)
   firstlost=next((features[i]['tick'] for i in range(1,len(features)) if features[i]['center'] is None and features[i-1]['center'] is not None),None)
   out.append({'episode':ep,'side':side,'run':pair[key],'native_strict':pair['native'][0 if side=='P0' else 1] and pair['strict'][0 if side=='P0' else 1]=='pass','visible_pre220':len(visible),'first_loss_after_visible':firstlost,'optimizer_calls':len(events),'first_optimizer':None if first is None else first['sphere_enclosure'],'optimizer_lost_calls':sum(not e.get('rgb_visible',False) for e in events),'nonzero_correction_calls':int(sum(max(abs(np.array(e.get('delta_rad',[0]))))>1e-5 for e in events)),'first_proximal_tracking_over_.5_after20':next((v['tick'] for v in features if v['tick']>20 and v['tracking_error_rad']>.5),None),'localization_error_median_m':float(np.median(f['geometry_error_m'])),'raw_ACT': 'recorded command from native process' if side=='P0' else 'not recorded; exact counterfactual reconstruction unknown','bounded_reference':'unknown historically for candidate; new domain logs separately','physical_effect':'candidate command/q and offline object traces differ; causality confounded by different RGB histories'})
   for name,cond in [('world_preferred',lambda v:v['x_world_minus_hand_motion_m'] is not None and v['x_world_minus_hand_motion_m']<-.01),('hand_preferred',lambda v:v['x_world_minus_hand_motion_m'] is not None and v['x_world_minus_hand_motion_m']>.01),('uncertain',lambda v:v['x_world_minus_hand_motion_m'] is None or abs(v['x_world_minus_hand_motion_m'])<=.01)]:
    h=[v for v in f['hidden_reappearance'] if cond(v)]
    mask.append({'episode':ep,'side':side,'bin':name,'windows':len(h),'world_median_m':float(np.median([v['world_error_m'] for v in h])) if h else None,'hand_median_m':float(np.median([v['hand_error_m'] for v in h])) if h else None,'world_wins':sum(v['world_error_m']<v['hand_error_m'] for v in h),'unit_warning':'overlapping windows diagnostic only, independent layout n=4'})
 write(SP/'historical_review.json',{'rows':out,'masking_by_layout':mask,'old_candidate_content_hashes':pairs['by_candidate_content'],'old_validation':'8 feasible_act_v2 pairs historical only; never tuned or reused','transform_correction':'v0 absolute error discarded; fixed-base full translation verified against frozen spawner','external_demo_prior':'user supplied 513a4600... 5 demonstration windows only; no online success evidence and no imported control thresholds'})
 content=['# 历史执行路径与反例','', '同一候选内容哈希核验：12个开发完整配对、12个独立布局；P0成功2，A成功1，同成1，A独赢0。1307不归因给修改。旧验证为另一候选feasible_act_v2的8局，单列，未用于调参。','', '|执行路径|腕位置|闭合|抬升/换球|回交ACT|四级证据|','|---|---|---|---|---|---|', '|原生ACT|ACT全双臂|ACT全手|ACT|一直原生|已实现/实际全程触发/命令与物理轨迹均有记录|', '|rgb_enclosure_v2|ACT|ACT决定时机；六指关节径向优化|ACT|门不满足或失测>8拍立即原输出|旧日志sphere_enclosure可证触发与非零修正；原始ACT提案缺失，不能精确反事实；1619整局退化|', '|tracked_contact_v1|ACT提案+局部六腕关节优化|六指关节联合优化|ACT|定位/接触门失败即ACT|源码+coordinated_contact日志+q/球运动；1307旧技能到达但末态失去，1609短整局不一致|', '|capture_skill_v1|contact/lift阶段自己决定右腕|12指变量与固定grip|几何门后试抬；新鲜RGB确认后回交，换球仍ACT|12拍混回，失败也回交|真实接管/优化/试抬已发生；几何误差小仍滑出，非稳定持握|','', '箱体运动不能全归因于Agent：A不改手腕，箱体关联动作来自ACT原输出及物理接触响应；录像和物体位姿只能证运动发生，没有接触真值时不能确认是哪根手指推动。B的腕控制须用自身非零差分另证。','', '|局/方法|前220拍定位|首次可见后丢失|首次优化|缺测优化次数|20拍后首次指关节误差>0.5rad|','|---|---:|---:|---:|---:|---:|']
 for r in out:content.append('|'+str(r['episode'])+'/'+r['side']+'|'+ '|'.join(str(r[k]) for k in ['visible_pre220','first_loss_after_visible','first_optimizer','optimizer_lost_calls','first_proximal_tracking_over_.5_after20'])+'|')
 content+=['','0.5rad是复盘描述阈值，未自动转成控制阈值。误差也见于成功轨迹，不能单独证明失效。最早有意义的分叉先看优化器首次触发，首帧初始保持另列。','', '遮挡检验用合法RGB/q初始化，隐藏8拍后对真实重见比较；固定世界与随掌预测都从同一可见起点开始。各布局重叠窗口不充当独立样本。前端可见率低、关联错误和已经发生的命令偏离需要分开；缺原始未压缩RGB时不能重建精确ACT提案。']
 (SP/'HISTORY_REVIEW.md').write_text('\n'.join(content));return out
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
