"""Serial dispatch of registered snapshots under the current authorization."""
import socket,os,time,fcntl,psutil
from subprocess import Popen
from pathlib import Path
from b2d import launch
from b2d.lab.core import *
from b2d.lab.storage import heartbeat
from b2d.lab.runner import run_plan,native_fatal
from .state import SP,budget,start_clock,live_pids,verify_tools,verify_card
from .stop_policy import constrain

def execute(cid,lock=None):
    verify_tools(lock)
    c=read(SP/'cards'/f'{slug(cid)}.json');verify_card(c);tv=c['tools']
    b=constrain(budget())
    if c['authorization_sha256']!=b['authorization_sha256']:raise PermissionError('Wrong authorization')
    batch=read(SP/'batches'/f'{c["batch"]}.json')
    if c not in batch['cards']:raise LabError('Card outside frozen batch')
    order=[v['id'] for v in batch['cards']];done={r['card_id']:r for r in lines(SP/'results.jsonl')}
    if cid in done:
        from .review import harvest
        return harvest(cid)
    if any(v not in done for v in order[:order.index(cid)]):raise LabError('AB/BA execution order violation')
    with (LAB/'worker.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('Another simulation owns worker lease')
        run=LAB/'runs'/c['run_id']
        if run.exists():
            if live_pids(run):raise LabError('Run active; monitor only')
            from .review import harvest
            return harvest(cid)
        for other in entities('run'):
            if other['state'] in ('starting','running') and live_pids(other['path']):raise LabError('Existing native processes active')
        snap=Path(c['snapshot']);verify_snapshot(snap);root=PROJECT/'data';verify_official(root)
        if heartbeat(projected_bytes=2_000_000_000)['status']=='pause':raise LabError('Storage pause')
        selected=read(root/'selection_assets_three_tasks.json')['files']
        missing=[r[3] for r in selected if not (root/r[2]/r[3]).is_file() or (root/r[2]/r[3]).stat().st_size!=r[4]]
        if missing:raise LabError('Missing official assets '+str(missing[:3]))
        with registry() as db:rows=db.execute('select study,task,split,episode from samples where run=?',(c['run_id'],)).fetchall()
        if rows!=[('golf27','27','paired',c['episodes'][0])]:raise LabError('Allocation mismatch')
        b=constrain(start_clock())
        if b['remaining_wall_s']<b['per_run_seconds']+120:raise LabError('Insufficient time before requested stop')
        return _launch(c,b,tv,run,snap,root)

def _launch(c,b,tv,run,snap,root):
    """Actual process boundary: tests replace this function, never a simulator."""
    cid=c['id']
    from .current import mark
    mark('executor_entered',card=cid,batch=c['batch'])
    run.mkdir(parents=True);(run/'audit').mkdir();(run/'train').mkdir();(run/'agent').mkdir()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    plan=run_plan('27','candidate' if c['candidate'] else 'act',c['episodes'][0],len(c['episodes']),c['steps'] if c['steps']<1190 else None,root=root,run=run,port=port,candidate=PROJECT/c['binding']['candidate'],snapshot_dir=snap,split=c['split'],service_module='b2d.lab.golf27.service')
    write(run/'control_parameters.json',c['parameters'])
    plan['server']+=['--parameters',str(run/'control_parameters.json')]
    plan['server']+=['--expected-snapshot',c['source_hash']]
    plan['authorization_id']=b['authorization_id']
    if c.get('diagnostic_source'):
        if plan['expected_seeds']!=c['expected_seeds']:raise LabError('Diagnostic Full seed drift')
        plan.update(evaluation_scope='diagnostic_replay',independent_validation_eligible=False,diagnostic_source=c['diagnostic_source'])
    manifest=dict(id=c['run_id'],study='golf27',task='27',condition='B',split=c['split'],candidate=c['candidate'] or 'act',candidate_hash=c['candidate_hash'],snapshot=str(snap),source_hash=snap.name,framework=verify_framework(),golf27_tools=tv,authorization_id=b['authorization_id'],effective_deadline=b['deadline'],effective_per_run_seconds=b['per_run_seconds'],stop_source=b['stop_source'],protocol_sha256=sha(PROTOCOL),created=time.time(),plan=plan,train=None,checkpoint=None,stress=None,parent=c.get('parent'),retention='evidence',allocated_steps=c['allocated_steps'],allocated_episodes=c['allocated_episodes'],card_id=cid,isolated_process=True,security_sandbox=False)
    write(run/'manifest.json',manifest);write(run/'commands.json',plan);write(run/'agent/selection.json',c)
    metadata={k:manifest[k] for k in ('study','split','allocated_steps','allocated_episodes','condition')}
    status=dict(state='starting',run_id=c['run_id'],owner_pid=os.getpid(),owner_created_at=psutil.Process(os.getpid()).create_time(),started=time.time());write(run/'status.json',status);register('run',c['run_id'],run,'starting',metadata)
    env=os.environ.copy()
    for k in list(env):
        if k.startswith(('B2D_','DEX2BENCH_')):del env[k]
    env.update(CUDA_VISIBLE_DEVICES='0',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONPATH=str(snap),B2D_AUDIT_DIR=str(run/'audit'),B2D_UPSTREAM_SHA=protocol()['upstream_sha'],DEX2BENCH_DATASET_ROOT=str(root.resolve()/'dex2bench_dataset'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',WANDB_MODE='disabled',DEX2BENCH_RECORD_STRIDE='1',DEX2BENCH_RECORD_RES='640',DEX2BENCH_RECORD_JPEG='85')
    write(run/'environment.json',{k:env[k] for k in ('CUDA_VISIBLE_DEVICES','PYTHONPATH','B2D_AUDIT_DIR','B2D_UPSTREAM_SHA','DEX2BENCH_DATASET_ROOT','DEX2BENCH_RECORD_STRIDE','DEX2BENCH_RECORD_RES','DEX2BENCH_RECORD_JPEG')})
    server=sim=None;begin=time.monotonic();last=0
    def refresh_bounds():
        current=constrain(budget())
        if current['authorization_sha256']!=c['authorization_sha256']:
            raise PermissionError('Authorization changed during execution')
        b['deadline']=min(b['deadline'],current['deadline'])
        b['per_run_seconds']=min(b['per_run_seconds'],current['per_run_seconds'])
        if time.time()>=b['deadline']:raise TimeoutError('Effective stop reached')
    try:
        with (run/'policy.log').open('w') as pl,(run/'simulator.log').open('w') as sl:
            refresh_bounds()
            server=Popen(plan['server'],cwd=plan['server_cwd'],env=env,stdout=pl,stderr=subprocess.STDOUT,start_new_session=True)
            status['server_pid']=server.pid;status['server_created_at']=psutil.Process(server.pid).create_time();write(run/'status.json',status)
            while True:
                if server.poll() is not None:raise LabError('Policy startup failed; policy.log retained')
                log=(run/'policy.log').read_text(errors='replace')
                if f'READY 127.0.0.1:{port}' in log or f'listening on 127.0.0.1:{port}' in log:break
                if time.monotonic()-begin>min(300,b['per_run_seconds']) or time.time()>b['deadline']:raise TimeoutError('Policy startup budget')
                if time.monotonic()-last>30:
                    refresh_bounds();heartbeat(run);last=time.monotonic()
                time.sleep(.2)
            sim=Popen(plan['simulator'],cwd=plan['cwd'],env=env,stdout=sl,stderr=subprocess.STDOUT,start_new_session=True)
            status.update(state='running',simulator_pid=sim.pid,simulator_created_at=psutil.Process(sim.pid).create_time());write(run/'status.json',status);register('run',c['run_id'],run,'running',metadata)
            while sim.poll() is None:
                if time.monotonic()-begin>b['per_run_seconds'] or time.time()>b['deadline']:raise TimeoutError('Run/study wall budget')
                if server.poll() not in (None,0):raise LabError('Policy failure')
                if time.monotonic()-last>30:
                    refresh_bounds()
                    guard=heartbeat(run,500_000_000);last=time.monotonic();verify_snapshot(snap)
                    append(run/'pid_checks.jsonl',dict(time=time.time(),server_pid=server.pid,server_alive=server.poll() is None,simulator_pid=sim.pid,simulator_alive=sim.poll() is None,elapsed_s=time.monotonic()-begin,remaining_wall_s=b['deadline']-time.time()))
                    if native_fatal((run/'simulator.log').read_text(errors='replace')):raise LabError('Native fatal error')
                    if guard['status']=='pause':raise LabError('Storage pause')
                time.sleep(.5)
            if sim.returncode:raise LabError('Simulator nonzero exit')
        status['native_episode_rows']=launch.validate_native_result(run,len(c['episodes']));status['state']='executed'
        verify_snapshot(snap);verify_official(root)
    except BaseException as e:status.update(state='failed',error=str(e),error_class=getattr(e,'kind',type(e).__name__))
    finally:
        launch.stop(sim);launch.stop(server);status.update(finished=time.time(),wall_seconds=time.monotonic()-begin);status['stage']='harvesting'
        heartbeat(run);write(run/'status.json',status);register('run',c['run_id'],run,status['state'],metadata)
    from .review import harvest
    return harvest(cid)
