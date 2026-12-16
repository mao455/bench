"""Pair isolated policy and simulator subprocesses with unique, auditable runs."""
import argparse
import json
import os
from pathlib import Path
import signal
import shutil
import hashlib
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from b2d.fetch import TASKS, write_json

PROJECT=Path(__file__).resolve().parents[1]
CHANNELS={'full':'inv_cov','none':'none','equi':'cov_only','inv':'inv_only'}


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(os.environ.get('B2D_ROOT',PROJECT/'data')))
    p.add_argument('--task',choices=TASKS,required=True)
    p.add_argument('--policy',choices=['act','dp','custom','probe'],required=True)
    p.add_argument('--channel',choices=CHANNELS,default='full')
    p.add_argument('--episodes',type=int,default=1)
    p.add_argument('--start-episode',type=int,default=0)
    p.add_argument('--seed',type=int,default=100000000)
    p.add_argument('--anchor-dir',type=Path)
    p.add_argument('--video',action='store_true')
    p.add_argument('--smoke-steps',type=int,help='Infrastructure test only, excluded from official scores')
    p.add_argument('--probe-joint')
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--gpu',default='0')
    p.add_argument('--timeout',type=float,default=3600)
    p.add_argument('--startup-timeout',type=float,default=300)
    p.add_argument('--sim-python',type=Path,default=PROJECT/'.envs/sim/bin/python')
    p.add_argument('--policy-python',type=Path,default=PROJECT/'.envs/policy/bin/python')
    return p


def budget(upstream,scene):
    # Run exactly the upstream budget helper in its expected working directory.
    result=subprocess.check_output(['bash','-c','source script/eval_budget.sh\neval_budget_compute "$1"\neval_budget_log','b2d',scene],cwd=upstream,text=True)
    import re
    found=re.search(r'episode_steps=(\d+)',result)
    if not found:raise RuntimeError(result)
    return int(found.group(1)),result.strip()


def commands(args,run,port):
    root=args.root.resolve();upstream=root/'Bench2Dex';scene,robot,act=TASKS[args.task]
    if args.episodes<1 or args.start_episode<0:raise ValueError('Finite positive episodes and nonnegative start required')
    if args.channel!='full' and not args.anchor_dir:raise ValueError('None/Equi/Inv require --anchor-dir')
    if args.policy=='dp' and args.task!='12':raise ValueError('Only task 12 DP is in scope')
    if args.policy=='probe' and not args.probe_joint:raise ValueError('Probe requires a verified, unloaded revolute joint name')
    if args.smoke_steps is not None and args.smoke_steps<1:raise ValueError('Smoke budget must be positive')
    steps,source=budget(upstream,scene)
    if args.smoke_steps:steps=args.smoke_steps;source='INFRASTRUCTURE SMOKE, NOT OFFICIAL SCORE'
    sim=[str(args.sim_python),str(upstream/'run_policy.py'),'--headless','--enable-rgb','--enable-generalization',
         '--task',f'scenes/{scene}.yaml','--robot-key',robot,'--active-dof','--policy-type','REMOTE',
         '--policy-name',args.policy.upper() if args.policy in ('act','dp') else 'local_'+args.policy,
         '--remote-host','127.0.0.1','--remote-port',str(port),'--generalization-profile',CHANNELS[args.channel],
         '--num-episodes',str(args.episodes),'--start-episode',str(args.start_episode),'--seed',str(args.seed),
         '--episode-steps',str(steps),'--warmup-steps','60','--output-dir',str(run/'metrics')]
    if args.anchor_dir:sim+=['--anchor-dir',str(args.anchor_dir.resolve())]
    if args.video:sim+=['--record-dir',str(run/'recordings'),'--record-all']
    required=[upstream/'run_policy.py',args.sim_python]
    if args.policy in ('custom','probe'):
        server=[str(PROJECT/'.venv/bin/python'),'-m','b2d.remote','--upstream',str(upstream),
                '--runtime-layout',str(run/'audit/layout.json'),'--expected-robot',robot,
                '--expected-sha',git_sha(upstream),'--trace',str(run/'policy_trace.jsonl'),'--port',str(port)]
        if args.policy=='probe':server+=['--probe-joint',args.probe_joint]
    else:
        model_dir=root/'policy_ckpt'/args.task/robot/(act if args.policy=='act' else 'dp')
        server=[str(args.policy_python),'script/policy_model_server.py','--host','127.0.0.1','--port',str(port),
                '--config',f'policy/{args.policy.upper()}/deploy_policy.yml','--overrides',
                '--policy_name',args.policy.upper(),'--task_name',scene,'--robot_key',robot,'--use_active_dof','true','--seed',str(args.seed)]
        if args.policy=='act':
            required += [model_dir/'policy_best.ckpt',model_dir/'dataset_stats.pkl']
            server+=['--ckpt_dir',str(model_dir),'--ckpt_name','policy_best.ckpt','--temporal_agg','true','--temporal_agg_k','0.2']
        else:
            ckpt=model_dir/'checkpoints/bs512_ep300.ckpt';required+=[ckpt]
            server+=['--checkpoint_path',str(ckpt),'--training_config_path','policy/DP/diffusion_policy/config/robot_dp_36_dex2scene_pretrained.yaml']
        required+=[args.policy_python]
    return {'server':server,'simulator':sim,'cwd':str(upstream),'budget':source,'required':[str(x) for x in required],
            'official_score_eligible':not args.smoke_steps and args.policy in ('act','dp'),'upstream_sha':git_sha(upstream)}


def git_sha(path):return subprocess.check_output(['git','rev-parse','HEAD'],cwd=path,text=True).strip()


def stop(process):
    if process is None or process.poll() is not None:return
    os.killpg(process.pid,signal.SIGTERM)
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=10)


def validate_native_result(run,expected):
    simlog=(run/'simulator.log').read_text(errors='replace')
    if '[run_policy] FATAL ERROR:' in simlog or '[ERROR] Episode' in simlog:
        raise RuntimeError('Upstream reported a fatal/episode error despite zero exit status; see simulator.log')
    rows=[]
    for path in (run/'metrics').rglob('per_episode.jsonl'):
        rows.extend(json.loads(line) for line in path.read_text().splitlines() if line.strip())
    if len(rows)!=expected:
        raise RuntimeError(f'Expected {expected} native episode rows, got {len(rows)}; incomplete run')
    for row in rows:
        if row.get('policy_query_count',1)<1 or row.get('terminated_reason') in ('policy_exception','exception','error'):
            raise RuntimeError('Native episode has no valid policy queries or terminated with an error')
    return len(rows)


def main():
    args=parser().parse_args()
    stamp=datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y%m%d_%H%M%S')
    run=PROJECT/'runs'/f'{stamp}_{args.task}_{args.policy}_{uuid.uuid4().hex[:8]}'
    run.mkdir(parents=True);(run/'audit').mkdir()
    server=sim=None;status={'state':'preflight','run':str(run),'started':time.time()}
    try:
        with socket.socket() as reserve:
            reserve.bind(('127.0.0.1',args.port));port=reserve.getsockname()[1]
        plan=commands(args,run,port)
        snapshot=run/'source_snapshot';snapshot.mkdir()
        sources={}
        for path in (PROJECT/'b2d').rglob('*.py'):
            rel=path.relative_to(PROJECT);dest=snapshot/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
            sources[str(rel)]=hashlib.sha256(path.read_bytes()).hexdigest()
        diff=subprocess.check_output(['git','diff','--','run_policy.py'],cwd=plan['cwd'],text=True)
        (snapshot/'upstream.patch').write_text(diff)
        plan['source_sha256']=sources;plan['upstream_patch_sha256']=hashlib.sha256(diff.encode()).hexdigest()
        write_json(run/'commands.json',plan)
        print(json.dumps({'run':str(run),**plan},indent=2),flush=True)
        if args.dry_run:status['state']='planned';return
        asset_manifest=args.root.resolve()/'selection_assets_three_tasks.json'
        if not asset_manifest.is_file():
            raise FileNotFoundError('Probe required shared asset selection before running Full evaluation')
        selected=json.loads(asset_manifest.read_text())['files']
        missing=[row[3] for row in selected if not (args.root.resolve()/row[2]/row[3]).is_file() or (args.root.resolve()/row[2]/row[3]).stat().st_size!=row[4]]
        if missing:
            raise RuntimeError(f'{len(missing)} assets missing; complete pinned selection before Full sampling, first: {missing[:3]}')
        for path in plan['required']:
            if not Path(path).is_file():raise FileNotFoundError(path)
        env=os.environ.copy();env.update({'CUDA_VISIBLE_DEVICES':args.gpu,'PYTHONUNBUFFERED':'1',
          'PYTHONPATH':str(PROJECT)+os.pathsep+plan['cwd'],'B2D_AUDIT_DIR':str(run/'audit'),
          'B2D_UPSTREAM_SHA':plan['upstream_sha'],'DEX2BENCH_DATASET_ROOT':str(args.root.resolve()/'dex2bench_dataset'),
          'HF_HUB_DISABLE_IMPLICIT_TOKEN':'1','WANDB_MODE':'disabled','PYTHONNOUSERSITE':'1','DEX2BENCH_RECORD_STRIDE':'1','DEX2BENCH_RECORD_RES':'640','DEX2BENCH_RECORD_JPEG':'85'})
        subprocess.run(['nvidia-smi'],stdout=(run/'gpu_before.txt').open('w'),check=False)
        start=time.monotonic()
        with (run/'policy.log').open('w') as plog,(run/'simulator.log').open('w') as slog:
            server=subprocess.Popen(plan['server'],cwd=plan['cwd'],env=env,stdout=plog,stderr=subprocess.STDOUT,start_new_session=True)
            status['server_pid']=server.pid;write_json(run/'status.json',status)
            # Never TCP-probe the one-connection custom service: wait for its readiness log.
            while True:
                if server.poll() is not None:raise RuntimeError(f'Policy exited before ready: {server.returncode}')
                content=(run/'policy.log').read_text(errors='replace')
                if f'READY 127.0.0.1:{port}' in content or f'listening on 127.0.0.1:{port}' in content:break
                if time.monotonic()-start>args.startup_timeout:raise TimeoutError('Policy startup timeout')
                time.sleep(.2)
            sim=subprocess.Popen(plan['simulator'],cwd=plan['cwd'],env=env,stdout=slog,stderr=subprocess.STDOUT,start_new_session=True)
            status.update(state='running',simulator_pid=sim.pid);write_json(run/'status.json',status)
            while sim.poll() is None:
                if time.monotonic()-start>args.timeout:raise TimeoutError('Run timeout')
                if server.poll() not in (None,0):raise RuntimeError(f'Policy exited: {server.returncode}')
                time.sleep(.5)
            status['simulator_returncode']=sim.returncode
            if sim.returncode:raise RuntimeError(f'Simulator exited: {sim.returncode}; see simulator.log')
        status['recorded_episode_rows']=validate_native_result(run,args.episodes)
        status['state']='completed'
        if args.video:
            from b2d.video import convert_directory
            status['videos']=convert_directory(run/'recordings',run/'videos')
            if not status['videos']:raise RuntimeError('Video requested but no recorded frames available')
    except BaseException as exc:
        status.update(state='failed',error=f'{type(exc).__name__}: {exc}')
        raise
    finally:
        stop(sim);stop(server);status['finished']=time.time();write_json(run/'status.json',status)
        print(f"RUN {run}: {status['state']}",flush=True)

if __name__=='__main__':main()
