"""Registered artificial stress, separate from the official protocol."""
from collections import deque
import numpy as np
from .service import clean_packet
class Stress:
    def __init__(self,config=None):
        self.config=config or {};self.reset()
        if set(self.config)-{'image_delay','joint_bias_rad','rng_seed'}:raise ValueError('Unsupported stress key')
        if self.config.get('image_delay',0) not in (0,1,2) or self.config.get('joint_bias_rad',0) not in (0,.002,.005):raise ValueError('Unregistered stress level')
        if self.config.get('image_delay',0) and self.config.get('joint_bias_rad',0):raise ValueError('One stress factor at a time')
    def reset(self):
        self.history=deque();self.bias=None
    def apply(self,packet,units=None):
        p=clean_packet(packet);q=p['joint_action']['qpos'].copy();delay=self.config.get('image_delay',0)
        if self.config.get('joint_bias_rad'):
            if self.bias is None:
                if units is None or len(units)!=len(q):raise ValueError('Bias requires explicit per-joint units')
                bound=self.config['joint_bias_rad'];self.bias=np.random.default_rng(self.config.get('rng_seed',0)).uniform(-bound,bound,len(q));self.bias[np.array(units)!='rad']=0
            q+=self.bias
        p['joint_action']['qpos']=q
        frames={k:{'rgb':v['rgb'].copy()} for k,v in p['observation'].items()}
        if not self.history:
            for _ in range(delay):self.history.append(frames)
        self.history.append(frames);p['observation']=self.history.popleft()
        return p
