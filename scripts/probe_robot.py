"""Unloaded native robot + official RPC action test. No task/randomization/score claims."""
import argparse,json,os,socket,subprocess,sys,time,uuid
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1];UP=PROJECT/'data/Bench2Dex'
sys.path[:0]=[str(PROJECT),str(UP)];os.chdir(UP)
from b2d.fetch import TASKS,write_json
from isaaclab.app import AppLauncher
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--task',choices=TASKS,default='12');p.add_argument('--output',type=Path,required=True);AppLauncher.add_app_launcher_args(p)
a=p.parse_args();a.enable_cameras=True;a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=False)
os.environ['DEX2BENCH_DATASET_ROOT']=str(PROJECT/'data/dex2bench_dataset');os.environ['B2D_AUDIT_DIR']=str(a.output/'audit');os.environ['B2D_UPSTREAM_SHA']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=UP,text=True).strip()
app=AppLauncher(a).app
import numpy as np,torch
import isaaclab.sim as sim_utils
from isaaclab.sim import SimulationContext
from isaaclab.sensors import Camera,CameraCfg
from robots import spawn_robot_by_key
from robots.active_dof_utils import get_active_dof_info_for_runtime,select_active,expand_to_full
from utils.runtime_helpers import write_articulation_targets
from b2d.runtime_audit import export_layout,record_step
from b2d.control import JointLayout
from b2d.launch import stop
from script.policy_rpc import RemotePolicyClient
import imageio.v2 as imageio
from PIL import Image,ImageDraw
scene,key,_=TASKS[a.task];sim=SimulationContext(sim_utils.SimulationCfg(dt=1/60,device='cuda:0'))
sim_utils.GroundPlaneCfg().func('/World/Ground',sim_utils.GroundPlaneCfg())
light=sim_utils.DomeLightCfg(intensity=2200,color=(.85,.85,.85));light.func('/World/Light',light)
runtime=spawn_robot_by_key(key,table_size=(2.2,1.1,.04),table_height=.75,task_dir=str(UP/'scenes'))
robot=runtime['interactive_objects']['global_robot']
camera=Camera(CameraCfg(prim_path='/World/DiagnosticCamera',update_period=0,height=640,width=960,data_types=['rgb'],spawn=sim_utils.PinholeCameraCfg(focal_length=24,focus_distance=3,horizontal_aperture=30,clipping_range=(.1,20))))
sim.reset();robot.write_joint_state_to_sim(robot.data.default_joint_pos, robot.data.default_joint_vel);robot.update(1/60)
camera.set_world_poses_from_view(torch.tensor([[2.3,-3.0,2.1]],device='cuda:0'),torch.tensor([[0.,.4,1.0]],device='cuda:0'))
info=get_active_dof_info_for_runtime(key,list(robot.data.joint_names));export_layout(robot,info,key,0,UP)
layout=JointLayout.from_dict(json.loads((a.output/'audit/layout.json').read_text()))
target=robot.data.default_joint_pos.clone()
# Explicit unloaded calibration pose keeps hands away from hard-stop numerical drift.
# This pose is diagnostic-only; original task reset and native baselines are untouched.
calibration=select_active(target[0].cpu().numpy(),info).copy()
for group in ('left_hand','right_hand'):
 for name in layout.groups[group]:
  idx=layout.names.index(name)
  calibration[idx]=layout.lower[idx]+.15*(layout.upper[idx]-layout.lower[idx])
write_json(a.output/'calibration_pose.json',{'reason':'Unloaded interior hand pose for directional tests, not task reset','active_joint_names':list(layout.names),'target':calibration.tolist()})
target[0,:]=torch.as_tensor(expand_to_full(calibration,info),device=target.device)
robot.write_joint_state_to_sim(target,torch.zeros_like(target));robot.update(1/60)
targets={id(robot):target}
for _ in range(240):write_articulation_targets([robot],targets);sim.step(render=False);robot.update(1/60)
sim.render();camera.update(1/60,force_recompute=True)
video=a.output/'unloaded_probe.mp4'
ffmpeg=subprocess.check_output([str(PROJECT/'.venv/bin/python'),'-c','import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())'],text=True).strip();os.environ['IMAGEIO_FFMPEG_EXE']=ffmpeg
results=[];server=client=None;step_global=0
try:
 with imageio.get_writer(str(video),fps=20,codec='libx264',quality=8) as writer:
  for group in ('left_arm','left_hand','right_arm','right_hand'):
   joint=next(n for n in layout.groups[group] if (('shoulder_pan' in n) if group.endswith('arm') else ('index_1' in n or 'finger2_joint2' in n or 'index_mcp' in n)))
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
   log=a.output/f'{group}_server.log';env=os.environ.copy();env['PYTHONPATH']=str(PROJECT)+os.pathsep+str(UP)
   cmd=[str(PROJECT/'.venv/bin/python'),'-m','b2d.remote','--upstream',str(UP),'--runtime-layout',str(a.output/'audit/layout.json'),'--expected-robot',key,'--expected-sha',os.environ['B2D_UPSTREAM_SHA'],'--probe-joint',joint,'--port',str(port),'--trace',str(a.output/f'{group}_policy.jsonl')]
   with log.open('w') as stream:
    server=subprocess.Popen(cmd,cwd=PROJECT,env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
    deadline=time.monotonic()+20
    while 'READY ' not in log.read_text():
     if server.poll() is not None or time.monotonic()>deadline:raise RuntimeError(f'Policy service failed: {log}')
     time.sleep(.1)
    client=RemotePolicyClient('127.0.0.1',port);client.reset_model(seed=0)
    rows=[]
    for frame in range(40):
     sim.render();camera.update(1/20,force_recompute=True);rgb=camera.data.output['rgb'][0,:,:,:3].cpu().numpy()
     q=select_active(robot.data.joint_pos[0].cpu().numpy(),info).copy()
     packet={'joint_action':{'qpos':q},'observation':{'cam_diagnostic':{'rgb':rgb}},'language':'Unloaded robot joint probe; not a benchmark episode'}
     action=np.asarray(client.get_action(packet))[0];full=expand_to_full(action,info);target[0,:]=torch.as_tensor(full,device=target.device)
     for _ in range(3):
      write_articulation_targets([robot],targets);sim.step(render=False);robot.update(1/60)
      record_step(len(results),step_global,robot,info,action,target,frame+1,0);step_global+=1
     measured=select_active(robot.data.joint_pos[0].cpu().numpy(),info).copy();rows.append((action.copy(),measured))
     pic=Image.fromarray(rgb);draw=ImageDraw.Draw(pic);draw.rectangle((0,0,960,55),fill='black');draw.text((12,10),f'UNLOADED INFRASTRUCTURE PROBE | task robot {a.task} | {group}',fill='white');draw.text((12,30),f'{joint} | 0.01 rad | frame {frame}',fill='white');writer.append_data(np.asarray(pic))
    client.close();client=None;stop(server);server=None
    raw=np.stack([r[0] for r in rows]);measured=np.stack([r[1] for r in rows]);idx=layout.names.index(joint)
    other=[i for i in range(len(layout.names)) if i!=idx]
    row={'group':group,'joint':joint,'command_peak_to_peak_rad':float(np.ptp(raw[:,idx])),'measured_peak_to_peak_rad':float(np.ptp(measured[:,idx])),'other_active_target_delta_max':float(np.max(np.abs(raw[:,other]-raw[0,other]))),'return_target_error':float(abs(raw[-1,idx]-raw[0,idx]))}
    row['command_measurement_correlation']=float(np.corrcoef(raw[:,idx],measured[:,idx])[0,1])
    row['passed']=row['command_measurement_correlation']>.7 and row['command_peak_to_peak_rad']>.009 and row['measured_peak_to_peak_rad']>.002 and row['other_active_target_delta_max']==0 and row['return_target_error']<1e-6
    results.append(row);write_json(a.output/'probe_results.json',{'task_robot':a.task,'evidence':'unloaded native robot through official RPC; not a task rollout','groups':results})
finally:
 if client:client.close()
 stop(server)
 write_json(a.output/'status.json',{'state':'passed' if len(results)==4 and all(r['passed'] for r in results) else 'failed','groups_completed':len(results)})
 app.close(wait_for_replicator=False,skip_cleanup=True)
if not all(r['passed'] for r in results):raise SystemExit('A probe failed; preserve traces and inspect measured response')
print(json.dumps(results,indent=2),flush=True)
