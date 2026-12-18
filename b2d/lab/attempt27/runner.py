"""New ledger/admission and recovery, reuse only the locked native command builder."""
import socket,subprocess,os,time,fcntl,psutil
from b2d import launch
from b2d.lab.core import *
from b2d.lab.storage import heartbeat
from b2d.lab.skill27.runner import run_plan,native_fatal
from .state import SP,verify_tools,candidate_hash,budget,live_pids,render

def card(cid):return read(SP/'cards'/f'{cid}.json')
def execute(cid):
    c=card(cid);
    if c['selection_sha256']!=sha(SP/'selections'/f"{c['selection']}.json"):raise LabError('Selection drift')
    if c.get('divergence_sha256') and sha(PROJECT/c['divergence'])!=c['divergence_sha256']:raise LabError('Frozen divergence evidence drift')
    for name,h in c.get('prediction_sources',{}).items():
        if sha(Path(c['snapshot'])/name)!=h:raise LabError('Snapshot prospective source drift')
    selection=read(SP/'selections'/f"{c['selection']}.json");done_ids={r['card_id'] for r in lines(SP/'results.jsonl')}
    if any(x not in done_ids for x in selection['order'][:selection['order'].index(cid)]):raise LabError('Locked execution order not satisfied')
    done=[r for r in lines(SP/'results.jsonl') if r['card_id']==cid]
    if done:return dict(already_finished=done[-1]['run_id'])
    if any(r['card_id']==cid and r['status']=='canceled_before_execution' for r in lines(SP/'dispositions.jsonl')):raise LabError('Card canceled before execution; allocation remains charged, use a new preregistered card for any new attempt')
    with (LAB/'worker.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('Another simulation owns worker lease')
        run=LAB/'runs'/c['run_id']
        if run.exists():
            if live_pids(run):raise LabError('Run active; monitor first')
            from .review import harvest
            return harvest(cid)
        for other in entities('run'):
            if other['state'] in ('starting','running') and live_pids(other['path']):raise LabError('Existing native processes active')
        from .state import eligibility
        option=next((o for o in selection['options'] if o['name']==c['option']),None)
        if option is None:raise LabError('Selected option missing; repair registration before run')
        current=eligibility(option['method'],lines(SP/'evidence.jsonl'))
        from .qualification import first400_assessment
        prefix_assessment=c['role']=='assessment' and first400_assessment(selection,option)
        if not current['eligible'] and c['role'] not in ('AA','frozen_reference') and not prefix_assessment:
            raise LabError('New evidence suspended queued behavior: '+str(current['reasons'])+'; preserve allocation and reselect an evidenced action')
        tv=verify_tools();b=budget()
        if b['remaining_wall_s']<60:raise LabError('Wall budget exhausted')
        if candidate_hash(c['candidate'])!=c['candidate_hash']:raise LabError('Registered candidate mutated')
        snap=Path(c['snapshot']);verify_snapshot(snap)
        if heartbeat(projected_bytes=len(c['episodes'])*2_000_000_000)['status']=='pause':raise LabError('Storage pause')
        root=PROJECT/'data';selected=read(root/'selection_assets_three_tasks.json')['files']
        missing=[r[3] for r in selected if not (root/r[2]/r[3]).is_file() or (root/r[2]/r[3]).stat().st_size!=r[4]]
        if missing:raise LabError('Missing official assets '+str(missing[:3]))
        # Verify the exact preregistered allocation still exists. Never call reserve twice.
        with registry() as db:
            rows=db.execute('select episode from samples where study=? and run=?',('attempt27',c['run_id'])).fetchall()
        if sorted(x[0] for x in rows)!=c['episodes']:raise LabError('Allocation mismatch')
        run.mkdir();(run/'audit').mkdir();(run/'train').mkdir();(run/'agent').mkdir()
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        plan=run_plan('27','candidate' if c['candidate'] else 'act',c['episodes'][0],len(c['episodes']),c['steps'] if c['steps']<1190 else None,root=root,run=run,port=port,candidate=c['candidate'],snapshot_dir=snap,split=c['split'])
        if c.get('prospective_sidecar'):
            plan['server'][plan['server'].index('b2d.lab.skill27.service')]='b2d.lab.attempt27.service'
        manifest=dict(id=c['run_id'],study='attempt27',task='27',condition='B',split=c['split'],candidate=c['candidate'] or 'act',candidate_hash=c['candidate_hash'],snapshot=str(snap),source_hash=snap.name,framework=verify_framework(),attempt27_tools=tv,protocol_sha256=sha(PROTOCOL),created=time.time(),plan=plan,train=None,checkpoint=None,stress=None,parent=c.get('parent'),retention='evidence',allocated_steps=c['allocated_steps'],allocated_episodes=c['allocated_episodes'],card_id=cid,isolated_process=True,security_sandbox=False)
        write(run/'manifest.json',manifest);write(run/'commands.json',plan);write(run/'agent/selection.json',c)
        metadata={k:manifest[k] for k in ('study','split','allocated_steps','allocated_episodes','condition')}
        status=dict(state='starting',run_id=c['run_id'],owner_pid=os.getpid(),owner_created_at=psutil.Process(os.getpid()).create_time(),started=time.time());write(run/'status.json',status);register('run',c['run_id'],run,'starting',metadata)
        env=os.environ.copy()
        for k in list(env):
            if k.startswith(('B2D_','DEX2BENCH_')):del env[k]
        env.update(CUDA_VISIBLE_DEVICES='0',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONPATH=str(snap)+os.pathsep+plan['cwd'],B2D_AUDIT_DIR=str(run/'audit'),B2D_UPSTREAM_SHA=protocol()['upstream_sha'],DEX2BENCH_DATASET_ROOT=str(root.resolve()/'dex2bench_dataset'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',WANDB_MODE='disabled',DEX2BENCH_RECORD_STRIDE='1',DEX2BENCH_RECORD_RES='640',DEX2BENCH_RECORD_JPEG='85')
        write(run/'environment.json',{k:env[k] for k in ('CUDA_VISIBLE_DEVICES','PYTHONPATH','B2D_AUDIT_DIR','B2D_UPSTREAM_SHA','DEX2BENCH_DATASET_ROOT','DEX2BENCH_RECORD_STRIDE','DEX2BENCH_RECORD_RES','DEX2BENCH_RECORD_JPEG')})
        server=sim=None;begin=time.monotonic();last=0
        try:
            with (run/'policy.log').open('w') as pl,(run/'simulator.log').open('w') as sl:
                server=subprocess.Popen(plan['server'],cwd=plan['cwd'],env=env,stdout=pl,stderr=subprocess.STDOUT,start_new_session=True)
                status['server_pid']=server.pid;write(run/'status.json',status)
                while True:
                    if server.poll() is not None:raise LabError('Policy startup failed; policy.log retained')
                    log=(run/'policy.log').read_text(errors='replace')
                    if f'READY 127.0.0.1:{port}' in log or f'listening on 127.0.0.1:{port}' in log:break
                    if time.monotonic()-begin>300 or time.time()>b['deadline']:raise TimeoutError('Policy startup budget')
                    if time.monotonic()-last>30:heartbeat(run);last=time.monotonic()
                    time.sleep(.2)
                sim=subprocess.Popen(plan['simulator'],cwd=plan['cwd'],env=env,stdout=sl,stderr=subprocess.STDOUT,start_new_session=True)
                status.update(state='running',simulator_pid=sim.pid);write(run/'status.json',status);register('run',c['run_id'],run,'running',metadata)
                while sim.poll() is None:
                    if time.monotonic()-begin>1800 or time.time()>b['deadline']:raise TimeoutError('Run/study wall budget')
                    if server.poll() not in (None,0):raise LabError('Policy failure')
                    if time.monotonic()-last>30:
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

def monitor(cid):
    c=card(cid);run=LAB/'runs'/c['run_id'];return dict(card=cid,run_id=c['run_id'],pids=live_pids(run),status=read(run/'status.json'),heartbeat=lines(run/'heartbeats.jsonl')[-1:])
