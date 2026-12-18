"""Actual candidate + inherited RPC dispatch regression on original first inputs."""
import sys,tempfile,contextlib,io,os
from pathlib import Path
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write
from .service import AttemptSession
from b2d.lab.service import LabSession

def main(method):
 src=PROJECT/'research/work/attempt27/B/rep1'/method;sys.path.insert(0,str(src))
 os.chdir(PROJECT/'data/Bench2Dex')
 from controller import Policy
 card=read(LAB/'studies/choice27/cards/C035.json');r=LAB/'runs'/card['run_id'];lp=r/'audit/layout_episode_001830.json';spec=read(lp)
 with tempfile.TemporaryDirectory(dir=LAB/'studies/attempt27') as tmp,h5py.File(next((r/'recordings').rglob('*.hdf5'))) as h:
  a=LabSession(Policy(),lp,spec['robot_key'],spec['upstream_sha'],run=Path(tmp)/'A')
  b=AttemptSession(Policy(),lp,spec['robot_key'],spec['upstream_sha'],run=Path(tmp)/'B')
  a.dispatch({'command':'reset'});b.dispatch({'command':'reset'});errors=[]
  for t in range(10):
   obs={'joint_action':{'qpos':h['robot/qpos'][t]},'language':'Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.','observation':{cam:{'rgb':np.array(Image.open(io.BytesIO(np.asarray(h[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB'))} for cam in h['cameras']}}
   with contextlib.redirect_stdout(io.StringIO()):
    aa=a.dispatch(dict(command='get_action_chunk',observation=obs));bb=b.dispatch(dict(command='get_action_chunk',observation=obs))
   errors.append(float(np.max(np.abs(aa-bb))))
  assert max(errors)==0,errors
  assert a.policy.act_queries==b.policy.act_queries==0
  out=dict(actual_policy_rpc_dispatch=True,first_tick_last_command_none=True,ticks=10,max_difference_rad=max(errors),ACT_calls=0)
  out['method']=method;write(LAB/'studies/attempt27'/f'{method}_rpc_instrumentation_regression.json',out);print(out)
if __name__=='__main__':main(sys.argv[1])
