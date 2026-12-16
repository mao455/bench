"""Small on-policy PPO using real REMOTE observations, never fabricated reward/done."""
import copy,json,math,random,time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from b2d.policies.custom import Policy
from .core import append,write,sha,digest
from .service import CAMERAS

def gae(rewards,values,next_values,terminated,truncated,valid,gamma=.99,lam=.95):
    advantage=np.zeros(len(rewards),np.float32);carry=0.
    for t in reversed(range(len(rewards))):
        if not valid[t]:carry=0.;continue
        delta=rewards[t]+gamma*(not terminated[t])*next_values[t]-values[t]
        carry=delta+gamma*lam*(not terminated[t])*(not truncated[t])*carry;advantage[t]=carry
    return advantage,advantage+np.asarray(values)
class ActorCritic(nn.Module):
    def __init__(self,obs_dim,act_dim):
        super().__init__();self.net=nn.Sequential(nn.Linear(obs_dim,64),nn.Tanh(),nn.Linear(64,64),nn.Tanh());self.mu=nn.Linear(64,act_dim);self.value=nn.Linear(64,1);self.logstd=nn.Parameter(torch.full((act_dim,),-.7))
        nn.init.zeros_(self.mu.weight);nn.init.zeros_(self.mu.bias)
    def forward(self,x):
        z=self.net(x);return self.mu(z),self.logstd.exp().expand(*x.shape[:-1],self.logstd.numel()),self.value(z).squeeze(-1)
def transformed_logp(mu,std,latent,scale):
    y=torch.tanh(latent)
    return (torch.distributions.Normal(mu,std).log_prob(latent)-torch.log(scale*(1-y*y)+1e-8)).sum(-1)
class PPOPolicy(Policy):
    def __init__(self,mode='train',output=None,checkpoint=None):
        self.mode=mode;self.output=Path(output);self.output.mkdir(parents=True,exist_ok=True);self.model=None;self.optim=None;self.pending=None;self.buffer=[];self.updates=0;self.sample_count=0;self.rollouts=0;self.checkpoint=Path(checkpoint) if checkpoint else None
        self.config={'algorithm':'PPO','lr':.0003,'gamma':.99,'lambda':.95,'clip':.2,'epochs':4,'batch_size':32,'seed':20261216,'goal':'pregrasp finger pre-shaping toward 10% of physical joint range; not calibrated aperture','reward':'100*(previous mean squared normalized goal error - next error) - 0.1*next error - 0.001*mean squared command delta','input':'measured q, previous commanded targets, five RGB channel means; no simulator truth','privileged':False,'prior_weights':False,'terminal':'last issued action lacks next RGB: invalid truncated transition, never success','normalization':'fixed physical joint range and RGB /255'}
        torch.set_num_threads(1);torch.manual_seed(self.config['seed']);np.random.seed(self.config['seed']);random.seed(self.config['seed']);super().__init__()
    def reset(self):
        self.pending=None;self.buffer=[];super().reset()
    def setup(self,obs):
        self.hand=np.array([i for i,n in enumerate(self.layout.names) if n in self.layout.groups['left_hand'] or n in self.layout.groups['right_hand']])
        self.span=self.layout.upper-self.layout.lower;self.goal=self.layout.lower[self.hand]+.1*self.span[self.hand]
        # Analytic bounded actuator map. Arms hold the previous legal command.
        self.center=self.layout.lower[self.hand]+.12*self.span[self.hand];self.scale=.10*self.span[self.hand]
        self.model=ActorCritic(len(obs.q)*2+15,len(self.hand));self.optim=torch.optim.Adam(self.model.parameters(),lr=self.config['lr'])
        if self.checkpoint:
            c=torch.load(self.checkpoint,map_location='cpu',weights_only=False)
            if c['layout_names']!=list(self.layout.names):raise ValueError('Checkpoint layout mismatch')
            self.model.load_state_dict(c['model']);self.optim.load_state_dict(c['optimizer']);self.updates=c['updates'];self.sample_count=c['sample_count'];torch.set_rng_state(c['rng']['torch']);np.random.set_state(c['rng']['numpy']);random.setstate(c['rng']['python'])
            write(self.output/'resume.json',{'checkpoint':str(self.checkpoint),'sha256':sha(self.checkpoint),'updates_restored':self.updates,'samples_restored':self.sample_count,'optimizer_restored':True,'rng_restored':True})
        write(self.output/'config.json',self.config)
        if self.mode=='train' and not self.checkpoint:self.save()
    def features(self,obs):
        span=np.maximum(self.span,1e-6);q=(obs.q-self.layout.lower)/span;cmd=(self.last_target-self.layout.lower)/span
        rgb=np.concatenate([obs.rgb[n].mean(axis=(0,1))/255 for n in CAMERAS])
        return np.concatenate([q,cmd,rgb]).astype(np.float32)
    def goal_error(self,obs):return float(np.mean(((obs.q[self.hand]-self.goal)/np.maximum(self.span[self.hand],1e-6))**2))
    def observe(self,obs):
        super().observe(obs)
        if self.model is None:self.setup(obs)
        feat=self.features(obs)
        if self.pending is not None:
            prior=self.pending;error=self.goal_error(obs);progress=100*(prior['goal_error']-error);penalty=-.1*error;motion=-.001*float(np.mean((prior['action']-prior['previous_target'])**2));reward=progress+penalty+motion
            with torch.no_grad():nv=float(self.model(torch.from_numpy(feat))[2])
            row={**prior,'next_obs':feat,'reward':reward,'reward_components':{'progress':progress,'error_penalty':penalty,'command_penalty':motion},'terminated':False,'truncated':False,'transition_valid':True,'next_value':nv}
            self.buffer.append(row);self.pending=None
            append(self.output/'transitions.jsonl',{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in row.items()})
            if self.mode=='train' and len(self.buffer)>=32:self.update()
    def act(self,obs):
        feat=self.features(obs)
        with torch.no_grad():
            mu,std,value=self.model(torch.from_numpy(feat));latent=mu if self.mode=='eval' else mu+std*torch.randn_like(mu);bounded=self.center+self.scale*torch.tanh(latent).numpy();logp=transformed_logp(mu,std,latent,torch.from_numpy(self.scale))
        result=self.last_target.copy();result[self.hand]=bounded
        self.sample_count+=1
        self.pending={'obs':feat,'action':result.copy(),'latent':latent.numpy(),'logp':float(logp),'value':float(value),'policy_version':self.updates,'goal_error':self.goal_error(obs),'previous_target':self.last_target.copy(),'sample':self.sample_count}
        return self.layout.pack(self.layout.unpack(result))[None,:]
    def update(self):
        rows=self.buffer;self.buffer=[]
        assert len(set(r['policy_version'] for r in rows))==1
        # Batch boundary truncation bootstraps from the actual next observation.
        rows[-1]['truncated']=True
        append(self.output/'batch_boundaries.jsonl',{'update':self.updates+1,'last_sample':rows[-1]['sample'],'truncated':True,'valid_next_obs':True,'bootstrap':rows[-1]['next_value'],'reason':'on-policy rollout boundary'})
        adv,returns=gae([r['reward'] for r in rows],[r['value'] for r in rows],[r['next_value'] for r in rows],[False]*len(rows),[r['truncated'] for r in rows],[True]*len(rows))
        x=torch.tensor(np.stack([r['obs'] for r in rows]));z=torch.tensor(np.stack([r['latent'] for r in rows]));old=torch.tensor([r['logp'] for r in rows]);advantages=torch.tensor((adv-adv.mean())/(adv.std()+1e-6));targets=torch.tensor(returns,dtype=torch.float32);scale=torch.from_numpy(self.scale)
        before=torch.cat([p.detach().flatten() for p in self.model.parameters()]);stats={}
        for _ in range(self.config['epochs']):
            mu,std,v=self.model(x);lp=transformed_logp(mu,std,z,scale);ratio=(lp-old).exp();objective=torch.minimum(ratio*advantages,ratio.clamp(.8,1.2)*advantages);entropy=torch.distributions.Normal(mu,std).entropy().sum(-1).mean();loss=-objective.mean()+.5*((v-targets)**2).mean()-.001*entropy
            self.optim.zero_grad();loss.backward();grad=float(nn.utils.clip_grad_norm_(self.model.parameters(),.5));self.optim.step()
            stats={'loss':float(loss),'gradient_norm':grad,'kl_estimate':float((old-lp).mean()),'clip_fraction':float(((ratio-1).abs()>.2).float().mean()),'latent_entropy':float(entropy)}
        after=torch.cat([p.detach().flatten() for p in self.model.parameters()]);self.updates+=1
        stats.update(update=self.updates,n=len(rows),sample_count=self.sample_count,parameter_delta_l2=float(torch.linalg.vector_norm(after-before)),reward_mean=float(np.mean([r['reward'] for r in rows])),reward_components={k:float(np.mean([r['reward_components'][k] for r in rows])) for k in rows[0]['reward_components']},time=time.time(),actual_remote_samples=True)
        if not np.isfinite(stats['gradient_norm']) or stats['parameter_delta_l2']==0:raise RuntimeError('Invalid or zero PPO update')
        append(self.output/'curves.jsonl',stats);self.save()
    def save(self):
        c={'model':self.model.state_dict(),'optimizer':self.optim.state_dict(),'normalization':{'lower':self.layout.lower,'upper':self.layout.upper,'kind':'fixed_joint_ranges_rgb255'},'rng':{'torch':torch.get_rng_state(),'numpy':np.random.get_state(),'python':random.getstate()},'config':self.config,'sample_count':self.sample_count,'updates':self.updates,'layout_names':list(self.layout.names),'source_sha256':sha(__file__),'dependencies':{'torch':torch.__version__,'numpy':np.__version__},'pending_transition_not_replayed':True}
        path=self.output/f'checkpoint_{self.updates:04d}.pt';tmp=path.with_suffix('.tmp');torch.save(c,tmp);tmp.replace(path);write(self.output/'latest.json',{'path':str(path),'sha256':sha(path),'updates':self.updates,'samples':self.sample_count})
        # Reload exact exported actor and check deterministic outputs on the same legal features.
        duplicate=copy.deepcopy(self.model);duplicate.load_state_dict(torch.load(path,map_location='cpu',weights_only=False)['model']);test=torch.zeros(self.model.net[0].in_features)
        with torch.no_grad():err=float(torch.max(torch.abs(self.model(test)[0]-duplicate(test)[0])))
        write(self.output/'export_check.json',{'checkpoint':str(path),'same_input_max_error':err,'exact':err==0,'frozen_inference':True})
    def finish_rollout(self,reason):
        if self.model is None:return
        if self.pending is not None:
            append(self.output/'transitions.jsonl',{**{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in self.pending.items()},'next_obs':None,'transition_valid':False,'truncated':True,'terminated':False,'reason':reason});self.pending=None
        if self.mode=='train' and self.buffer:self.update()
        if self.mode=='train':self.save()
        write(self.output/'summary.json',{'mode':self.mode,'updates':self.updates,'total_samples':self.sample_count,'goal':'pregrasp finger readiness only','task_success_claim':False,'reason':reason})
