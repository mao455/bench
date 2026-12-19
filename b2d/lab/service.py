"""Experiment service: compatible writable Policy attributes and pure logging hooks."""
import argparse,importlib.util,json,socket,sys,time
from pathlib import Path
import numpy as np
from b2d.remote import Session,serve_connection
from b2d.control import Obs
from b2d.policies.custom import Policy
from .core import append,write,read,sha,verify_snapshot,LabError
CAMERAS=('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right')
def clean_packet(packet,strict=True):
    o=Obs.from_remote(packet)
    if strict:
        for name in CAMERAS:
            if name not in o.rgb or o.rgb[name].shape!=(480,640,3):raise ValueError('Missing or malformed camera '+name)
    return {'joint_action':{'qpos':o.q},'language':o.instruction,'observation':{k:{'rgb':v} for k,v in o.rgb.items() if k in CAMERAS}}
def classify(m,u):
    if m is None or u is None:return 'unknown'
    if u<0:raise ValueError('Negative uncertainty')
    return 'pass' if m-u>=0 else 'fail' if m+u<0 else 'unknown'
class LabSession(Session):
    def __init__(self,*args,run=None,strict=True,stress=None,**kwargs):
        super().__init__(*args,**kwargs);self.run=Path(run) if run else None;self.episode=-1;self.tick=0;self.strict=strict;self.reset_index=0;self.stress=stress
    def dispatch(self,request):
        start=time.monotonic();command=request['command']
        if command=='reset':
            if hasattr(self.policy,'finish_rollout'):self.policy.finish_rollout('reset_without_terminal_observation')
            result=super().dispatch({'command':'reset'})
            self.reset_index+=1;self.tick=0
            if self.stress:self.stress.reset()
            self.episode=read(self.layout_path).get('episode_idx',self.reset_index) if self.layout_path else self.reset_index
            if self.run:append(self.run/'audit/session_events.jsonl',{'kind':'reset','episode':self.episode,'reset_index':self.reset_index,'monotonic':time.monotonic()})
            return result
        if command=='close':
            if hasattr(self.policy,'finish_rollout'):self.policy.finish_rollout('close_without_terminal_observation')
            return super().dispatch(request)
        packet=clean_packet(request['observation'],self.strict)
        if self.stress:
            layout=read(self.layout_path);units=[layout['units'][n] for n in layout['active_joint_names']]
            packet=self.stress.apply(packet,units)
            if self.run and self.tick==0:write(self.run/'audit/stress_applied.json',{'config':self.stress.config,'bias':self.stress.bias.tolist() if self.stress.bias is not None else None,'units':units})
        obs=Obs.from_remote(packet)
        if command=='get_action_chunk':
            self.tick+=1
            prior=self.policy.last_target
            error=None if prior is None else float(np.max(np.abs(obs.q-prior)))
            # Prior-command tracking is an engineering diagnostic, not a grasp prediction.
            m=None if error is None else .15-error
            if self.run:
                append(self.run/'agent/predictions.jsonl',{'episode':self.episode,'query':self.tick,'time_monotonic':time.monotonic(),'hypothesis':'tracking-v1','margin_rad':m,'uncertainty_rad':.02,'prediction':classify(m,.02),'window_policy_ticks':1,'known_before_action':True})
        result=super().dispatch({'command':command,'observation':packet})
        if command=='get_action_chunk' and (result.shape[0]!=1):raise ValueError('Main custom interface requires K=1')
        if self.run:
            row={'episode':self.episode,'reset_index':self.reset_index,'query':self.tick,'command':command,'wall_monotonic':start,'decision_rpc_dispatch_s':time.monotonic()-start,'q':obs.q.tolist(),'instruction':obs.instruction,'cameras':{n:{'shape':list(im.shape),'sha256':__import__('hashlib').sha256(im.tobytes()).hexdigest(),'black':not bool(np.any(im))} for n,im in obs.rgb.items()},'action':None if result is None else result.tolist()}
            append(self.run/'audit/decisions.jsonl',row)
            if self.tick in (1,20,40) and command=='get_action_chunk':
                target=self.run/'audit/observations';target.mkdir(exist_ok=True)
                np.savez_compressed(target/f'{self.episode}_{self.tick}.npz',q=obs.q,**obs.rgb)
        return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--run',type=Path,required=True);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--robot',required=True);p.add_argument('--port',type=int,required=True);p.add_argument('--candidate');p.add_argument('--parameters',type=Path);p.add_argument('--stress',type=Path);p.add_argument('--mode',choices=['train','eval']);p.add_argument('--checkpoint',type=Path);a=p.parse_args()
    if a.candidate and a.mode:raise ValueError('Candidate and training/evaluation mode require an explicit learner implementation')
    if a.parameters and not a.candidate:raise ValueError('Control parameters require an explicit candidate')
    sm=verify_snapshot(a.snapshot);sys.path.insert(0,str(a.upstream))
    from script import policy_rpc
    if a.candidate:
        candidate=(a.snapshot/a.candidate).resolve()
        if not candidate.is_relative_to(a.snapshot.resolve()):raise ValueError('Candidate outside snapshot')
        import yaml
        spec=yaml.safe_load((candidate/'candidate.yaml').read_text())
        if spec['input_fields']!=['q','rgb','instruction']:raise ValueError('Candidate input permission mismatch')
        entry=(candidate/spec['entry']).resolve()
        if not entry.is_relative_to(candidate):raise ValueError('Entry escapes candidate')
        sys.path.append(str(candidate));modspec=importlib.util.spec_from_file_location('lab_candidate',entry);mod=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(mod)
        policy=mod.Policy()
        if a.parameters:
            parameters=read(a.parameters)
            if set(parameters)-set(spec.get('runtime_parameters',[])):raise ValueError('Undeclared control parameter')
            policy.configure(parameters)
        source={'module':str(entry),'sha256':sha(entry),'candidate_spec':spec}
    elif a.mode:
        from .rl import PPOPolicy
        policy=PPOPolicy(mode=a.mode,output=a.run/'train',checkpoint=a.checkpoint);source={'module':str(Path(sys.modules[PPOPolicy.__module__].__file__)),'mode':a.mode}
    else:policy=Policy();source={'module':str(Path(sys.modules[Policy.__module__].__file__)),'mode':'hold'}
    write(a.run/'loaded_policy.json',{'source':source,'snapshot':sm['id'],'interpreter':sys.executable,'session_module':__file__,'security_sandbox':False})
    from .stress import Stress
    stress=Stress(read(a.stress)) if a.stress else None
    session=LabSession(policy,a.run/'audit/layout.json',a.robot,'ef3bbc61446d3bcd0694ab66641a5e992e59031a',trace=a.run/'policy_trace.jsonl',run=a.run,stress=stress)
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);sock.bind(('127.0.0.1',a.port));sock.listen(1);print(f'READY 127.0.0.1:{a.port}',flush=True)
        conn,_=sock.accept()
        try:
            with conn:serve_connection(conn,policy_rpc,session)
        finally:
            if hasattr(policy,'finish_rollout'):policy.finish_rollout('connection_closed')
            verify_snapshot(a.snapshot)
if __name__=='__main__':main()
