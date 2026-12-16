"""One CLI, one registry, same functions for agents and humans."""
import argparse,contextlib,json,subprocess,sys,time
from pathlib import Path
from .core import *
FAMILIES={'doctor':['inspect'],'spec':['inspect'],'tools':['list'],'study':['init','plan','run'],'run':['execute','plan'],'resume':['execute'],'status':['inspect'],'observe':['inspect'],'plan':['fk','ik','trajectory'],'replay':['inspect'],'probe':['plan','run'],'predict':['register'],'select':['rank'],'compare':['paired'],'audit':['run'],'rl':['train','resume','eval','export'],'video':['index'],'report':['generate'],'storage':['inspect'],'gc':['inspect'],'transfer':['import','align','diagnose'],'session':['plan','fixture']}

def parser():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('tool',choices=FAMILIES);p.add_argument('action',nargs='?')
    p.add_argument('--name',default='first27');p.add_argument('--task',choices=['12','27','34'],default='27');p.add_argument('--profile',default='pilot');p.add_argument('--policy',choices=['hold','act','dp','candidate'],default='hold');p.add_argument('--root',type=Path);p.add_argument('--channel',choices=['full','none','equi','inv'],default='full');p.add_argument('--anchor-dir',type=Path);p.add_argument('--samples',type=Path);p.add_argument('--protocol',type=Path);p.add_argument('--run-id');p.add_argument('--other-run');p.add_argument('--candidate',type=Path);p.add_argument('--checkpoint',type=Path);p.add_argument('--stress',type=Path);p.add_argument('--input',type=Path);p.add_argument('--output',type=Path);p.add_argument('--split',choices=['preflight','p0','probe','paired','validation','train','holdout','official'],default='preflight');p.add_argument('--start-episode',type=int,default=1001);p.add_argument('--episodes',type=int,default=1);p.add_argument('--steps',type=int);p.add_argument('--condition',choices=['F','H','B'],default='B');p.add_argument('--json',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--no-video',action='store_true');return p

def registry_schema():
    options={a.dest:{'type':('boolean' if a.const is True else 'integer' if a.type is int else 'string'),'default':str(a.default) if isinstance(a.default,Path) else a.default,'choices':a.choices} for a in parser()._actions if a.dest not in ('help','tool','action')}
    return {'version':'1','tools':{n:{'actions':v,'input_schema':{'type':'object','properties':options},'output_schema':{'type':'object','required':['ok','tool','result','error','resources','evidence','next_step']},'plan_supported':True,'error_classes':['invalid_input','path_denied','protocol_drift','snapshot_drift','budget_exhausted','unavailable','simulator_failure','storage_pause']} for n,v in FAMILIES.items()}}
def getrun(id):return within(LAB/'runs'/slug(id),LAB/'runs',True)
def main():
    a=parser().parse_args();begin=time.monotonic();out=None
    try:
        if a.protocol and sha(a.protocol)!=sha(PROTOCOL):raise LabError('Protocol argument differs from frozen protocol')
        if a.samples:
            samples=read(a.samples);indices=[int(r['episode']) for r in samples]
            if not indices or len(set(indices))!=len(indices) or indices!=list(range(indices[0],indices[0]+len(indices))):raise LabError('This worker requires a nonduplicated contiguous sample list; use separate runs otherwise')
            a.start_episode=indices[0];a.episodes=len(indices)
        if a.action and a.action not in FAMILIES[a.tool]:raise LabError('Unknown action for tool')
        if a.tool=='tools':out=registry_schema()
        elif a.tool=='study':
            from .workflow import init,study_plan,pipeline
            if a.action=='init':out={'planned':'study initialization'} if a.dry_run else init(a.name,a.task,a.profile)
            elif a.action=='plan' or a.dry_run:out=study_plan(a.name)
            else:out=pipeline(a.name)
        elif a.tool=='spec':out={'task':a.task,'config':read(PROJECT/f'configs/tasks/{a.task}.json'),'protocol':{k:v for k,v in protocol().items() if k!='authoritative_requirements'}}
        elif a.tool=='doctor':
            from .storage import heartbeat
            lock=verify_official(a.root or PROJECT/'data');out={'framework':verify_framework(),'upstream_verified':True,'files_checked':len(lock['files']),'storage':heartbeat(),'bootstrap':(LAB/'bootstrap_path.txt').read_text().strip(),'protocol_sha256':sha(PROTOCOL)}
        elif a.tool in ('run','probe') or (a.tool=='rl' and a.action in ('train','resume','eval')):
            from .runner import execute
            mode=None
            if a.tool=='rl':
                mode='eval' if a.action=='eval' else 'train'
                if a.action in ('resume','eval') and not a.checkpoint:raise LabError('--checkpoint is required')
                a.policy='candidate';a.split='train'
                if a.start_episode==1001:a.start_episode={'train':4001,'resume':4002,'eval':4003}[a.action]
                if a.steps is None:a.steps=64 if mode=='eval' else 128
            out=execute(study=a.name,task=a.task,policy=a.policy,split=a.split,start=a.start_episode,episodes=a.episodes,steps=a.steps,candidate=a.candidate,train=mode,checkpoint=a.checkpoint,condition=a.condition,dry_run=a.dry_run or a.action=='plan',root=a.root,video=not a.no_video,stress=a.stress,channel=a.channel,anchor_dir=a.anchor_dir)
        elif a.tool=='resume':
            from .runner import execute
            r=getrun(a.run_id);m=read(r/'manifest.json');s=read(r/'status.json')
            if s['state']=='completed':raise LabError('Completed attempt cannot be resumed')
            p=m['plan'];out=execute(study=m['study'],task=m['task'],policy=p['policy'],split=m['split'],start=p['start'],episodes=p['episodes'],steps=p['policy_steps'] if not p['protocol_match']['official_budget'] else None,parent=m['id'],candidate=Path(m['candidate']) if m['plan']['policy']=='candidate' and not m['train'] else None,train=m['train'],checkpoint=m['checkpoint'],condition=m['condition'],channel=p.get('channel','full'),anchor_dir=p.get('anchor_dir'),dry_run=a.dry_run)
        elif a.tool=='status':out={'study':read(study_path(a.name)/'study.json'),'state':read(study_path(a.name)/'state.json'),'runs':[r for r in entities('run') if r['metadata'].get('study')==a.name]}
        elif a.tool in ('observe','replay','video'):
            r=getrun(a.run_id)
            if a.tool=='video':out=read(r/'videos/index.json')
            elif a.tool=='replay':out={'mode':'recorded state/action inspection; no closed-loop claim','recordings':[str(p) for p in (r/'recordings').rglob('*.hdf5')],'audit':str(r/'audit/summary.json'),'command_replay_backend':'unavailable; use original closed-loop run for changed histories'}
            else:out={'layout':read(r/'audit/layout.json'),'summary':read(r/'audit/summary.json'),'observations':[str(p) for p in (r/'audit/observations').glob('*.npz')]}
        elif a.tool=='audit':
            from .evaluation import audit_run
            out={'planned':'read-only evaluator','run':a.run_id} if a.dry_run else audit_run(getrun(a.run_id))
        elif a.tool=='compare':
            from .evaluation import compare_runs
            out=compare_runs(getrun(a.run_id),getrun(a.other_run))
        elif a.tool=='predict':
            from .workflow import preregister
            out=read(a.input) if a.dry_run else preregister(a.name,read(a.input))
        elif a.tool=='select':
            pool=read(a.input)
            if any('outcome' in r or 'success' in r for r in pool):raise LabError('Selection pool contains revealed outcomes')
            out={'ranked':sorted(pool,key=lambda r:abs(r.get('margin',float('inf')))),'purpose':'active difficulty set, not population SR'}
        elif a.tool=='plan':
            from . import geometry
            data=read(a.input);out={'planned':a.action,'input':data} if a.dry_run else getattr(geometry,{'fk':'fk','ik':'ik','trajectory':'time_parameterize'}[a.action])(**data)
        elif a.tool=='rl' and a.action=='export':
            if not a.checkpoint:raise LabError('Checkpoint required')
            out={'checkpoint':str(a.checkpoint.resolve()),'sha256':sha(a.checkpoint),'loader':'b2d.lab.rl.PPOPolicy(mode=eval)','copy_required':False}
        elif a.tool=='storage':
            from .storage import heartbeat
            out=heartbeat()
        elif a.tool=='gc':
            from .storage import gc
            out=gc(apply=a.apply and not a.dry_run)
        elif a.tool=='report':
            from .report import report
            out={'planned':'report','study':a.name} if a.dry_run else report(a.name)
        elif a.tool=='session':
            from .workflow import session_plan,stage_fixture
            out=stage_fixture(a.condition,LAB/'tmp/workflow_fixtures') if a.action=='fixture' and not a.dry_run else session_plan('predict',PROJECT/'research/work',read(a.input) if a.input else {})
        elif a.tool=='transfer':
            data=read(a.input)
            if data.get('units')!='SI' or not isinstance(data.get('events'),list):raise LabError('Transfer logs require SI units and named timestamped events')
            events=data['events'];origin=events[0]['time_s'] if events else 0
            out={'evidence_type':'synthetic' if data.get('synthetic') else 'user-supplied offline real log','aligned_events':[{**e,'relative_time_s':e['time_s']-origin} for e in events],'real_device_commands':False,'diagnosis':'Event-based alignment only; compatible robot/sensor and calibration checks required','calibration':data.get('calibration')}
        else:raise LabError('Backend unavailable','unavailable',False,'Use a registered alternative backend.')
        envelope={'ok':True,'tool':a.tool,'result':out,'error':None,'resources':{'wall_seconds':time.monotonic()-begin},'evidence':str(a.output) if a.output else None,'next_step':None}
    except Exception as e:
        envelope={'ok':False,'tool':a.tool,'result':None,'error':{'class':getattr(e,'kind',type(e).__name__),'message':str(e),'retryable':getattr(e,'retryable',False)},'resources':{'wall_seconds':time.monotonic()-begin},'evidence':None,'next_step':getattr(e,'next_step','Inspect evidence and retry explicitly.')}
    if a.output:write(within(a.output,LAB),envelope)
    print(json.dumps(envelope,ensure_ascii=False,indent=2));sys.exit(0 if envelope['ok'] else 1)
if __name__=='__main__':main()
