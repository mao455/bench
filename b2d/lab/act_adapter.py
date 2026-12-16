"""Same official model and preprocessing, clean observation-to-packet adapter."""
import os
from pathlib import Path
import numpy as np
import yaml
from b2d.policies.custom import Policy as Hold
class OfficialACT(Hold):
    def __init__(self,layout=None):
        self.native=None
        super().__init__(layout)
        # Resource location is supplied by the verified runner cwd, never used as task evidence.
        upstream=Path.cwd()
        from script.policy_sessions import load_policy_session
        config=yaml.safe_load((upstream/'policy/ACT/deploy_policy.yml').read_text())
        config.update(robot_key='multi_ur5_wuji_with_flange',task_name='27_ball_box_loading',use_active_dof=True,device='cuda:0',temporal_agg=True,temporal_agg_k=.2,ckpt_dir=str(upstream.parent/'policy_ckpt/27/multi_ur5_wuji_with_flange/act'),ckpt_name='policy_best.ckpt')
        self.native=load_policy_session('ACT',config)
    def reset(self):
        super().reset()
        if self.native is not None:self.native.reset(seed=None)
    @staticmethod
    def packet(obs):
        cameras={k:{'rgb':v} for k,v in obs.rgb.items()}
        cameras.update(head_camera=cameras['cam_overhead'],left_camera=cameras['cam_wrist_left'],right_camera=cameras['cam_wrist_right'])
        return {'joint_action':{'qpos':obs.q},'language':obs.instruction,'observation':cameras}
    def act(self,obs):
        return np.asarray(self.native.get_action_chunk(self.packet(obs)),dtype=np.float32)
