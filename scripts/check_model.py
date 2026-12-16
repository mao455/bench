"""Official model CUDA inference smoke. Synthetic inputs, not a closed-loop score."""
import argparse,json,os,pickle,sys,time
from pathlib import Path
import numpy as np
import torch,yaml
PROJECT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(PROJECT));sys.path.insert(0,str(PROJECT/'data/Bench2Dex'))
from b2d.fetch import TASKS
p=argparse.ArgumentParser();p.add_argument('--task',choices=TASKS,required=True);p.add_argument('--policy',choices=['act','dp'],required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--hdf5',type=Path);a=p.parse_args()
root=PROJECT/'data';up=root/'Bench2Dex';os.chdir(up)
from script.policy_sessions import load_policy_session
scene,robot,act=TASKS[a.task]
config=yaml.safe_load((up/f'policy/{a.policy.upper()}/deploy_policy.yml').read_text())
config.update(robot_key=robot,task_name=scene,use_active_dof=True,seed=100000000,device='cuda:0',temporal_agg=True,temporal_agg_k=.2)
if a.policy=='act':
 ckpt=root/'policy_ckpt'/a.task/robot/act
 config.update(ckpt_dir=str(ckpt),ckpt_name='policy_best.ckpt')
 with (ckpt/'dataset_stats.pkl').open('rb') as f:stats=pickle.load(f)
 q=np.asarray(stats['qpos_mean'],dtype=np.float32)
else:
 config.update(checkpoint_path=str(root/'policy_ckpt'/a.task/robot/'dp/checkpoints/bs512_ep300.ckpt'),training_config_path=str(up/'policy/DP/diffusion_policy/config/robot_dp_36_dex2scene_pretrained.yaml'))
 maps=yaml.safe_load((up/'robots/active_dof_maps.yml').read_text());q=np.zeros(maps['robots'][robot]['active_dof'],np.float32)
started=time.monotonic();session=load_policy_session(a.policy.upper(),config);session.reset(seed=100000000)
image=np.full((480,640,3),127,np.uint8)
obs={'joint_action':{'qpos':q,'vector':q},'language':'Synthetic infrastructure inference probe','observation':{c:{'rgb':image} for c in ['cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right','head_camera','right_camera','left_camera','front_camera']}}
input_kind='synthetic RGB and qpos; NOT a task rollout'
if a.hdf5:
 import h5py,io
 from PIL import Image
 from robots.active_dof_utils import get_active_dof_info_for_hdf5,select_active
 source=a.hdf5.resolve()
 info=get_active_dof_info_for_hdf5(str(source))
 if info is None or info.robot_key!=robot:raise ValueError('HDF5 robot metadata missing/mismatched')
 with h5py.File(source,'r') as f:
  valid=np.asarray(f['frame_valid'],dtype=bool)
  usable=np.flatnonzero(valid & (np.asarray(f['time/sim_step'])<int(f['meta/homing_start_sim_step'][()])))
  frame=int(usable[0]);q=select_active(np.asarray(f['robot/qpos'][frame]),info)
  cameras={}
  for name in ['cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right']:
   blob=np.asarray(f[f'cameras/{name}/rgb'][frame],dtype=np.uint8).tobytes()
   cameras[name]={'rgb':np.asarray(Image.open(io.BytesIO(blob)).convert('RGB'))}
  cameras.update({'head_camera':cameras['cam_overhead'],'right_camera':cameras['cam_wrist_right'],'left_camera':cameras['cam_wrist_left']})
  obs={'joint_action':{'qpos':q,'vector':q},'observation':cameras,'language':yaml.safe_load((up/'scenes'/f'{scene}.yaml').read_text())['description']}
 input_kind=f'offline recorded RGB/qpos from {source}, valid pre-homing frame {frame}; NOT a closed-loop rollout'
torch.cuda.synchronize();t=time.monotonic();actions=np.asarray(session.get_action_chunk(obs));torch.cuda.synchronize()
assert actions.ndim==2 and actions.shape[1]==q.size and np.isfinite(actions).all(),actions.shape
result={'task':a.task,'policy':a.policy,'input':input_kind,'shape':list(actions.shape),'finite':True,'inference_seconds':time.monotonic()-t,'total_seconds':time.monotonic()-started,'peak_cuda_allocated_bytes':torch.cuda.max_memory_allocated(),'first_action':actions[0].tolist()}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
