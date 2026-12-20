"""Use the original command builder without changing official simulation code."""
import argparse,os,socket,subprocess,time,uuid
from pathlib import Path
from b2d import launch
from .core import *
from .storage import heartbeat

def run_plan(task='27',policy='hold',start=1001,episodes=1,steps=None,channel='full',root=None,run=None,port=9000,candidate=None,snapshot_dir=None,train=None,checkpoint=None,split='preflight',video=True,stress=None,anchor_dir=None,service_module="b2d.lab.service"):
    if candidate and train:raise LabError('Candidate and learning modes require separate implementations')
    if service_module not in ('b2d.lab.service','b2d.lab.golf27.service'):raise LabError('Unsupported service module')
    root=Path(root or PROJECT/'data').resolve();run=Path(run or LAB/'runs/PLAN')
    args=launch.parser().parse_args(['--task',str(task),'--policy',policy if policy in ('act','dp') else 'custom','--root',str(root),'--start-episode',str(start),'--episodes',str(episodes)])
    args.channel=channel;args.video=video;args.smoke_steps=steps;args.anchor_dir=Path(anchor_dir) if anchor_dir else None
    # Legacy builder uses its own project root; replace only output/server inputs here.
    args.sim_python=PROJECT/'.envs/sim/bin/python';args.policy_python=PROJECT/'.envs/policy/bin/python'
    plan=launch.commands(args,run,port)
    plan['server_cwd']=plan['cwd'] if policy in ('act','dp') else str(snapshot_dir or 'PLAN')
    namespace=protocol()['seed']['train_namespace'] if split=='train' else (200000000 if channel=='full' else 100000000)
    cmd=plan['simulator'];cmd[cmd.index('--seed')+1]=str(namespace)
    if channel=='full':cmd+=['--inv-cov-seed',str(namespace)]
    plan.update(channel=channel,anchor_dir=str(anchor_dir) if anchor_dir else None,task=str(task),policy=policy,start=start,episodes=episodes,policy_steps=steps or protocol()['tasks'][str(task)],expected_seeds=[namespace+int(task)*100000+i-1 for i in range(start,start+episodes)],evaluation_scope='short_preflight' if steps else 'development_full_budget',protocol_match={'official_budget':steps is None,'official_randomization':True,'asset_pool':'shared_asset_pool','split':split,'main_inputs':True},namespace=namespace)
    if policy not in ('act','dp'):
        python=PROJECT/'.envs/policy/bin/python' if candidate or train else PROJECT/'.venv/bin/python'
        plan['server']=[str(python),'-m',service_module,'--upstream',str(root/'Bench2Dex'),'--run',str(run),'--port',str(port),'--robot',launch.TASKS[str(task)][1],'--snapshot',str(snapshot_dir or 'PLAN')]
        if candidate:plan['server']+=['--candidate',str(Path(candidate).resolve().relative_to(PROJECT))]
        if train:plan['server']+=['--mode',train]
        if checkpoint:plan['server']+=['--checkpoint',str(Path(checkpoint).resolve())]
        if stress:plan['server']+=['--stress',str(Path(stress).resolve())]
    return plan

def _execute(study='first27',task='27',policy='hold',split='preflight',start=1001,episodes=1,steps=None,candidate=None,train=None,checkpoint=None,parent=None,condition='B',dry_run=False,root=None,video=True,stress=None,channel='full',anchor_dir=None):
    proto=protocol();framework=verify_framework();sp=study_path(study)
    if not (sp/'study.json').exists():raise LabError('Initialize the study first')
    if str(task)!='27':raise LabError('This pilot only executes task 27; use plan for 12/34')
    if dry_run:return run_plan(task,policy,start,episodes,steps,root=root,candidate=candidate,train=train,checkpoint=checkpoint,split=split,video=video,stress=stress,channel=channel,anchor_dir=anchor_dir)
    receipt=read(sp/'study.json').get('execution_authorization',{})
    if receipt.get('simulation_authorized') is not True or receipt.get('framework_version')!=framework['version'] or receipt.get('deadline',0)<=time.time():
        raise LabError('Study configuration is not a current execution authorization','authorization_required')
    if train and receipt.get('training_authorized') is not True:
        raise LabError('No current training authorization','authorization_required')
    root=Path(root or PROJECT/'data');verify_official(root)
    if channel!='full':
        if not anchor_dir:raise LabError('Non-Full channel needs an explicit anchor directory')
        from .data import anchor_inventory
        anchor_inventory(Path(anchor_dir).glob('*.hdf5'),channel)
    if stress:
        if policy in ('act','dp'):raise LabError('Native baselines remain unchanged; use a separately labelled candidate for stress')
        from .stress import Stress
        Stress(read(stress))
    if steps is not None and not 1<=steps<=proto['tasks'][str(task)]:raise LabError('Invalid short horizon')
    if episodes<1:raise LabError('Finite episodes required')
    previous=[r for r in entities('run') if r['metadata'].get('study')==study]
    if split=='train':
        total=sum(r['metadata'].get('allocated_steps',0) for r in previous if r['metadata'].get('split')=='train')
        if total+episodes*(steps or 1190)>proto['budgets']['rl_samples_including_eval']:raise LabError('Pilot RL budget exceeded','budget_exhausted')
    elif split in ('p0','probe','paired'):
        used=sum(r['metadata'].get('allocated_episodes',0) for r in previous if r['metadata'].get('split')==split)
        limit={'p0':3,'probe':6,'paired':12}[split]
        if used+episodes>limit:raise LabError('Pilot split budget exceeded','budget_exhausted')
    if heartbeat(projected_bytes=episodes*2_000_000_000)['status']=='pause':raise LabError('Insufficient disk reserve','storage_pause',True)
    selected=read(root/'selection_assets_three_tasks.json')['files']
    missing=[r[3] for r in selected if not (root/r[2]/r[3]).is_file() or (root/r[2]/r[3]).stat().st_size!=r[4]]
    if missing:raise LabError(f'Missing selected assets: {missing[:3]}','assets_missing',True)
    snap=snapshot(candidate);snapmeta=verify_snapshot(snap)
    key=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8];run=LAB/'runs'/key
    reserve(study,task,split,list(range(start,start+episodes)),condition,digest([snap.name,policy,sha(checkpoint) if checkpoint else None,train,sha(stress) if stress else None]),key,parent)
    run.mkdir(parents=True);(run/'audit').mkdir();(run/'train').mkdir();(run/'agent').mkdir()
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    plan=run_plan(task,policy,start,episodes,steps,root=root,run=run,port=port,candidate=candidate,snapshot_dir=snap,train=train,checkpoint=checkpoint,split=split,video=video,stress=stress,channel=channel,anchor_dir=anchor_dir)
    if stress:
        stress_input=read(stress);write(run/'stress.json',stress_input);(run/'stress.json').chmod(0o444)
        plan['server'][plan['server'].index('--stress')+1]=str(run/'stress.json')
        plan['stress_sha256']=sha(run/'stress.json')
    manifest={'id':key,'study':study,'task':str(task),'condition':condition,'split':split,'parent':parent,'candidate':str(candidate) if candidate else policy,'snapshot':str(snap),'framework':framework,'source_hash':snap.name,'protocol_sha256':sha(PROTOCOL),'created':time.time(),'plan':plan,'train':train,'checkpoint':str(checkpoint) if checkpoint else None,'stress':read(stress) if stress else None,'retention':'evidence','isolated_process':True,'security_sandbox':False,'allocated_steps':episodes*plan['policy_steps'],'allocated_episodes':episodes}
    write(run/'manifest.json',manifest);write(run/'commands.json',plan)
    selection={'purpose':split,'rule':'preregistered sequential development sample; outcome unavailable at selection','episodes':list(range(start,start+episodes)),'seeds':plan['expected_seeds'],'selection_time':time.time(),'active_boundary_selection':False,'confounds':'Full shared asset pool; not independent unseen assets'}
    write(run/'agent/selection.json',selection)
    for seed in plan['expected_seeds']:
        append(run/'agent/sample_predictions.jsonl',{'sample_key':digest([str(task),seed]),'time':time.time(),'prediction':'unknown','reason':'No prospective legal stage evidence for this new layout; no fabricated boundary confidence','hypothesis':'act_temporal_v1' if policy=='act' else 'tracking-v1','source_snapshot':snap.name})
    metadata={k:manifest[k] for k in ('study','split','allocated_steps','allocated_episodes','condition')}
    status={'state':'starting','run_id':key,'started':time.time()};write(run/'status.json',status);register('run',key,run,'starting',metadata)
    print(json.dumps({'run_id':key,'path':str(run),'seeds':plan['expected_seeds']}),flush=True)
    env=os.environ.copy()
    for k in list(env):
        if k.startswith(('B2D_','DEX2BENCH_')):del env[k]
    env.update(CUDA_VISIBLE_DEVICES='0',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONPATH=str(snap)+os.pathsep+plan['cwd'],B2D_AUDIT_DIR=str(run/'audit'),B2D_UPSTREAM_SHA=proto['upstream_sha'],DEX2BENCH_DATASET_ROOT=str(root.resolve()/'dex2bench_dataset'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',WANDB_MODE='disabled',DEX2BENCH_RECORD_STRIDE='1',DEX2BENCH_RECORD_RES='640',DEX2BENCH_RECORD_JPEG='85')
    write(run/'environment.json',{k:env[k] for k in ('CUDA_VISIBLE_DEVICES','PYTHONPATH','B2D_AUDIT_DIR','B2D_UPSTREAM_SHA','DEX2BENCH_DATASET_ROOT','DEX2BENCH_RECORD_STRIDE','DEX2BENCH_RECORD_RES','DEX2BENCH_RECORD_JPEG')})
    server=sim=None;begin=time.monotonic();last=0
    deadline=receipt['deadline']
    receipt_digest=digest(receipt)
    try:
        with (run/'policy.log').open('w') as pl,(run/'simulator.log').open('w') as sl:
            if time.time()>=deadline:raise TimeoutError('Execution authorization expired before dispatch')
            server=subprocess.Popen(plan['server'],cwd=plan['server_cwd'],env=env,stdout=pl,stderr=subprocess.STDOUT,start_new_session=True)
            while True:
                if time.time()>=deadline:raise TimeoutError('Execution authorization expired during startup')
                if server.poll() is not None:raise LabError('Policy exited before ready; inspect policy.log','policy_startup')
                log=(run/'policy.log').read_text(errors='replace')
                if f'READY 127.0.0.1:{port}' in log or f'listening on 127.0.0.1:{port}' in log:break
                if time.monotonic()-begin>300:raise TimeoutError('Policy startup timeout')
                time.sleep(.2)
            sim=subprocess.Popen(plan['simulator'],cwd=plan['cwd'],env=env,stdout=sl,stderr=subprocess.STDOUT,start_new_session=True)
            status.update(state='running',server_pid=server.pid,simulator_pid=sim.pid);write(run/'status.json',status);register('run',key,run,'running',metadata)
            while sim.poll() is None:
                if time.time()>=deadline:raise TimeoutError('Execution authorization expired')
                if time.monotonic()-begin>proto['budgets']['per_run_seconds']:raise TimeoutError('Run time budget')
                if server.poll() not in (None,0):raise LabError('Policy exited; inspect policy.log','policy_failure')
                if time.monotonic()-last>30:
                    guard=heartbeat(run,500_000_000);last=time.monotonic();verify_snapshot(snap)
                    if digest(read(sp/'study.json').get('execution_authorization',{}))!=receipt_digest:
                        raise LabError('Execution authorization changed during run','authorization_drift')
                    if guard['status']=='pause':raise LabError('Storage pause; checkpoint at latest completed batch','storage_pause',True)
                time.sleep(.5)
            if sim.returncode:raise LabError('Simulator nonzero exit','simulator_failure')
        status['native_episode_rows']=launch.validate_native_result(run,episodes)
        if server.poll() is None:
            try:server.wait(timeout=10)
            except subprocess.TimeoutExpired:pass
        verify_snapshot(snap);verify_official(root)
        if stress and sha(run/'stress.json')!=plan['stress_sha256']:raise LabError('Stress configuration drift')
        from .evaluation import audit_run
        status['audit']=audit_run(run)
        if video:
            from b2d.video import convert_directory
            status['videos']=convert_directory(run/'recordings',run/'videos')
            if not status['videos']:raise LabError('Missing requested video','recording_missing')
            for v in status['videos']:v['source_sha256']=sha(v['source']);v['run_id']=key;v['candidate_sha256']=snap.name
            write(run/'videos/index.json',status['videos'])
        status['state']='completed'
    except BaseException as e:
        status.update(state='failed',error=str(e),error_class=getattr(e,'kind',type(e).__name__))
    finally:
        launch.stop(sim);launch.stop(server);status.update(finished=time.time(),wall_seconds=time.monotonic()-begin)
        heartbeat(run);write(run/'status.json',status);register('run',key,run,status['state'],metadata)
    return {'run_id':key,'path':str(run),**status}


def execute(*args,**kwargs):
    if kwargs.get('dry_run'):return _execute(*args,**kwargs)
    import fcntl
    LAB.mkdir(parents=True,exist_ok=True)
    with (LAB/'worker.lock').open('a') as guard:
        try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('Another lab worker holds the GPU lease','worker_busy',True)
        return _execute(*args,**kwargs)


def native_fatal(log):
    return any(line.startswith('[run_policy] FATAL ERROR:') for line in log.splitlines())
