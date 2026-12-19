"""Re-evaluate original conditions separately; never replace official scoring."""
import sys,h5py,numpy as np,yaml
from b2d.lab.core import PROJECT,read,write,sha
from .signals import SP,card_source

def main(cid):
 up=PROJECT/'data/Bench2Dex';sys.path.insert(0,str(up));from success import condition_evaluator as ce
 c,r=card_source(cid,'attempt27');ep=c['episodes'][0];file=next((r/'recordings').rglob(f'episode_{ep:06d}.hdf5'));cfg=yaml.safe_load((up/'scenes/27_ball_box_loading.yaml').read_text());rows=[]
 with h5py.File(file) as f:
  n=len(f['robot/qpos'])
  for i,stage in enumerate(cfg['metrics']['stages']):
   cond=stage['success_condition'];zone=next(v for v in cond['conditions'] if v['type']=='object_in_container_zone');a,b=zone['object'],zone['container'];poses=f[f'objects/{a}/pose_world'][:];box=f[f'objects/{b}/pose_world'][:];vel=f[f'objects/{a}/lin_vel_world'][:];inside=[];good=[];leaves=[]
   for op,bp,v in zip(poses,box,vel):
    state={a:dict(pose_world=op,lin_vel_world=v),b:dict(pose_world=bp)};inside.append(bool(ce.evaluate_condition_tree(zone,state,{'dt':.05})));good.append(bool(ce.evaluate_condition_tree(cond,state,{'dt':.05})));leaves.append([bool(ce.evaluate_condition_tree(node,state,{'dt':.05})) for node in cond['conditions']])
   final_bad=[dict(condition=cond['conditions'][j],false_ticks=[t for t in range(max(0,n-10),n) if not leaves[t][j]]) for j in range(len(cond['conditions'])) if not all(leaves[t][j] for t in range(max(0,n-10),n))]
   rows.append(dict(object_index=i,stage=stage['id'],final_spatial_inside=inside[-1],last10_spatial_inside=all(inside[-10:]),last10_full_condition=all(good[-10:]),last10_speed_m_s=np.linalg.norm(vel[-10:],axis=1).tolist(),last10_failing_conditions=final_bad,final_window_tick_range=[max(0,n-10),n-1]))
 out=dict(card=cid,n=n,stages=rows,final_spatial_inside_count=sum(s['final_spatial_inside'] for s in rows),terminal_stable_object_count=sum(s['last10_full_condition'] for s in rows),strict_result_unchanged=True,source_sha256=sha(file),scope='separate original geometric-zone and complete stage conditions; stable object count ignores order and is NOT a substitute task score')
 write(SP/f'{cid}_terminal_state_audit.json',out);print(cid,out['final_spatial_inside_count'],out['terminal_stable_object_count'],[(s['stage'],s['final_spatial_inside'],s['last10_full_condition'],s['last10_failing_conditions']) for s in rows],flush=True)
if __name__=='__main__':
 for cid in sys.argv[1:]:main(cid)
