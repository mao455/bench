"""Isaac initialization and real PhysX stepping; infrastructure test, no task claim."""
import argparse,json,time
from pathlib import Path
from isaaclab.app import AppLauncher
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);AppLauncher.add_app_launcher_args(p)
a=p.parse_args();app=AppLauncher(a).app
import isaaclab.sim as sim_utils
from isaaclab.sim import SimulationContext
start=time.monotonic()
sim=SimulationContext(sim_utils.SimulationCfg(dt=1/60,device='cuda:0'))
sim_utils.GroundPlaneCfg().func('/World/Ground',sim_utils.GroundPlaneCfg())
cfg=sim_utils.CuboidCfg(size=(.1,.1,.1),rigid_props=sim_utils.RigidBodyPropertiesCfg(),mass_props=sim_utils.MassPropertiesCfg(mass=1),collision_props=sim_utils.CollisionPropertiesCfg())
from isaaclab.assets import RigidObject, RigidObjectCfg
box=RigidObject(RigidObjectCfg(prim_path='/World/Box',spawn=cfg,init_state=RigidObjectCfg.InitialStateCfg(pos=(0,0,.5))))
sim.reset()
for _ in range(60):
 sim.step(render=False)
 box.update(1/60)
from pxr import UsdGeom
import omni.usd
prim=omni.usd.get_context().get_stage().GetPrimAtPath('/World/Box')
pos=box.data.root_pos_w[0].cpu().tolist()
assert .02 < pos[2] < .15, f'PhysX body did not settle on ground: {pos}'
result={'physics_steps':60,'physics_dt':1/60,'final_position':list(pos),'seconds':time.monotonic()-start,'evidence':'Isaac startup and physics only; not a Bench2Dex task'}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
app.close(wait_for_replicator=False, skip_cleanup=True)
