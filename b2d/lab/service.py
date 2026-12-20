"""Experiment service: compatible writable Policy attributes and pure logging hooks."""
import argparse,importlib.util,json,socket,sys,time
from pathlib import Path
import numpy as np
from b2d.remote import Session,serve_connection
from b2d.control import Obs
from b2d.policies.custom import Policy
from .core import append,write,read,sha,verify_snapshot,LabError,within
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
    def action_metadata(self):return {}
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
            prior=None if self.policy.last_target is None else self.policy.last_target.copy()
            error=None if prior is None else float(np.max(np.abs(obs.q-prior)))
            # Prior-command tracking is an engineering diagnostic, not a grasp prediction.
            m=None if error is None else .15-error
            if self.run:
                append(self.run/'agent/predictions.jsonl',{'episode':self.episode,'query':self.tick,'time_monotonic':time.monotonic(),'hypothesis':'tracking-v1','margin_rad':m,'uncertainty_rad':.02,'prediction':classify(m,.02),'window_policy_ticks':1,'known_before_action':True})
        result=super().dispatch({'command':command,'observation':packet})
        if command=='get_action_chunk' and (result.shape[0]!=1):raise ValueError('Main custom interface requires K=1')
        if self.run:
            row={'episode':self.episode,'reset_index':self.reset_index,'query':self.tick,'command':command,'wall_monotonic':start,'decision_rpc_dispatch_s':time.monotonic()-start,'q':obs.q.tolist(),'instruction':obs.instruction,'cameras':{n:{'shape':list(im.shape),'sha256':__import__('hashlib').sha256(im.tobytes()).hexdigest(),'black':not bool(np.any(im))} for n,im in obs.rgb.items()},'action':None if result is None else result.tolist()}
            if command=='get_action_chunk':
                row.update(tick=self.tick-1,names=list(self.policy.layout.names),
                    last_command=None if prior is None else prior.tolist(),
                    issued=self.policy.last_target.tolist(),**self.action_metadata())
            append(self.run/'audit/decisions.jsonl',row)
            if self.tick in (1,20,40) and command=='get_action_chunk':
                target=self.run/'audit/observations';target.mkdir(exist_ok=True)
                np.savez_compressed(target/f'{self.episode}_{self.tick}.npz',q=obs.q,**obs.rgb)
        return result

def load_candidate(snapshot_dir,candidate,parameters=None,expected_snapshot=None):
    snapshot_dir=Path(snapshot_dir).resolve()
    manifest=verify_snapshot(snapshot_dir)
    if manifest.get('schema')!=2:
        raise LabError('Historical source requires its matching isolated reader')
    if expected_snapshot is not None and manifest['id']!=expected_snapshot:
        raise LabError('Registered snapshot was replaced','snapshot_drift')
    binding=manifest['binding']
    if candidate!=binding['candidate']:
        raise LabError('Candidate differs from the frozen relative entry')
    parameters=binding['parameters'] if parameters is None else parameters
    if parameters!=binding['parameters']:
        raise LabError('Runtime parameters differ from registration')
    folder=within(snapshot_dir/candidate,snapshot_dir,True)
    import yaml
    spec=yaml.safe_load((folder/'candidate.yaml').read_text())
    if spec.get('input_fields')!=['q','rgb','instruction']:
        raise LabError('Candidate input permission mismatch')
    entry=within(folder/spec['entry'],folder,True)
    if str(entry.relative_to(snapshot_dir))!=binding['entry']:
        raise LabError('Candidate manifest entry drift')
    local_names={path.stem for path in folder.glob('*.py')}
    for name in local_names:
        existing=sys.modules.get(name)
        if existing is not None and Path(getattr(existing,'__file__','')).resolve().parent!=folder:
            raise LabError('Candidate module already loaded from another source: '+name)
    sys.path.insert(0,str(folder))
    loader=importlib.util.spec_from_file_location('lab_candidate',entry)
    module=importlib.util.module_from_spec(loader)
    sys.modules['lab_candidate']=module
    loader.loader.exec_module(module)
    policy=module.Policy()
    if parameters:
        if set(parameters)-set(spec.get('runtime_parameters',[])) or not hasattr(policy,'configure'):
            raise LabError('Candidate does not accept its frozen parameters')
        policy.configure(parameters)
    loaded={}
    for name in local_names|{'lab_candidate'}:
        module=sys.modules.get(name)
        if module is None:continue
        path=Path(module.__file__).resolve()
        if path.parent!=folder or str(path.relative_to(snapshot_dir)) not in manifest['files']:
            raise LabError('Candidate imported an unsealed module: '+name)
        loaded[name]=dict(path=str(path.relative_to(snapshot_dir)),sha256=sha(path))
    return policy,dict(module=str(entry),sha256=sha(entry),candidate_spec=spec,
                       parameters=parameters,loaded_modules=loaded)


def verify_service_location(snapshot_dir):
    root=Path(snapshot_dir).resolve()
    for name,module in list(sys.modules.items()):
        if name=='b2d' or name.startswith('b2d.'):
            path=getattr(module,'__file__',None)
            if path is not None and not Path(path).resolve().is_relative_to(root):
                raise LabError('Service imported development-tree module: '+name)


def main(session_type=LabSession):
    p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--run',type=Path,required=True);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--robot',required=True);p.add_argument('--port',type=int,required=True);p.add_argument('--candidate');p.add_argument('--parameters',type=Path);p.add_argument('--stress',type=Path);p.add_argument('--mode',choices=['train','eval']);p.add_argument('--checkpoint',type=Path);p.add_argument('--expected-snapshot');a=p.parse_args()
    if a.candidate and a.mode:raise ValueError('Candidate and training/evaluation mode require an explicit learner implementation')
    if a.parameters and not a.candidate:raise ValueError('Control parameters require an explicit candidate')
    sm=verify_snapshot(a.snapshot);verify_service_location(a.snapshot)
    if a.expected_snapshot and sm['id']!=a.expected_snapshot:raise LabError('Snapshot identity mismatch')
    sys.path.insert(0,str(a.upstream))
    from script import policy_rpc
    if a.candidate:
        policy,source=load_candidate(a.snapshot,a.candidate,
            read(a.parameters) if a.parameters else None,a.expected_snapshot)
    elif a.mode:
        from .rl import PPOPolicy
        policy=PPOPolicy(mode=a.mode,output=a.run/'train',checkpoint=a.checkpoint);source={'module':str(Path(sys.modules[PPOPolicy.__module__].__file__)),'mode':a.mode}
    else:policy=Policy();source={'module':str(Path(sys.modules[Policy.__module__].__file__)),'mode':'hold'}
    write(a.run/'loaded_policy.json',{'source':source,'snapshot':sm['id'],'interpreter':sys.executable,'session_module':__file__,'security_sandbox':False})
    from .stress import Stress
    stress=Stress(read(a.stress)) if a.stress else None
    verify_service_location(a.snapshot)
    session=session_type(policy,a.run/'audit/layout.json',a.robot,'ef3bbc61446d3bcd0694ab66641a5e992e59031a',trace=a.run/'policy_trace.jsonl',run=a.run,stress=stress)
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);sock.bind(('127.0.0.1',a.port));sock.listen(1);print(f'READY 127.0.0.1:{a.port}',flush=True)
        conn,_=sock.accept()
        try:
            with conn:serve_connection(conn,policy_rpc,session)
        finally:
            if hasattr(policy,'finish_rollout'):policy.finish_rollout('connection_closed')
            verify_snapshot(a.snapshot)
if __name__=='__main__':main()
