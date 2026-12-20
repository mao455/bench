"""Bounded optional independent CLI sessions and explicitly labelled offline fixtures."""
import json,os,subprocess,time
from pathlib import Path
from .core import *
SCHEMA={'type':'object','properties':{'conclusion':{'type':'string'},'evidence':{'type':'array','items':{'type':'string'}},'artifacts':{'type':'array','items':{'type':'string'}},'falsifier':{'type':'string'},'status':{'type':'string','enum':['pass','fail','unknown']}},'required':['conclusion','evidence','artifacts','falsifier','status'],'additionalProperties':False}
def prepare(role,context,workdir,output,model='gpt-6-astra',limits=None):
    output=within(output,LAB);output.mkdir(parents=True,exist_ok=True)
    workdir=within(workdir,PROJECT/'research/work',True)
    limits=limits or {};write(output/'schema.json',SCHEMA)
    roles=dict(F='Fixed workflow without prospective hypothesis selection.',
        H='Freeze a falsifiable prediction before new outcomes; use preregistered development layouts.',
        B='As H, with boundary selection using unrevealed legal features.',
        baseline='Implement the registered control.',explore='Compare mechanisms and competing explanations.',
        implement='Modify the active implementation within the authorized scope.',
        predict='Read-only prediction before outcomes; do not modify policy or backfill.',
        review='Read-only independent evidence, pairing, permission and cost review.')
    if role not in roles:raise LabError('Unknown session role')
    condition=context.get('condition')
    if role in ('F','H','B') and condition not in (None,role):raise LabError('Cross-condition context')
    for evidence in context.get('evidence',[]):
        if isinstance(evidence,dict) and evidence.get('condition') not in (None,condition):raise LabError('Foreign condition evidence')
    prompt=(PROJECT/'configs/research/prompts/common.md').read_text()+'\n\n'+roles[role]+'\n\n'+json.dumps(context,ensure_ascii=False)
    (output/'context.md').write_text(prompt)
    command=['codex','exec','--json','--sandbox','read-only' if role in ('predict','review') else 'workspace-write','--model',model,'--cd',str(workdir),'--output-schema',str(output/'schema.json'),'-o',str(output/'answer.json'),'-']
    manifest={'role':role,'context_sha256':sha(output/'context.md'),'model_requested':model,'model_actual':None,'reasoning_effort':limits.get('reasoning_effort'),'command':command,'limits':limits,'cli_version':subprocess.check_output(['codex','--version'],text=True).strip(),'mode':'independent_cli','paid_execution_enabled':False}
    write(output/'session.json',manifest);return manifest

def invoke(manifest,output):
    # This version intentionally follows the pilot's fixed no-additional-paid-calls policy.
    # New user-authorized protocol versions can enable this backend with bounded limits.
    if not protocol()['budgets']['paid_sessions_enabled']:raise LabError('Independent paid calls disabled by frozen protocol','session_disabled',False,'Use single_session or offline_fixture; new authorization requires a new protocol version.')
    limit=manifest['limits']
    if not all(limit.get(k,0)>0 for k in ('calls','tokens','cost_usd','wall_seconds')):raise LabError('Explicit session caps required')
    if os.environ.get('B2D_NESTED_SESSION'):raise LabError('Nested sessions forbidden')
    output=within(output,LAB,True)
    if sha(output/'context.md')!=manifest['context_sha256']:raise LabError('Context drift')
    env=os.environ.copy();env['B2D_NESTED_SESSION']='1'
    started=time.monotonic()
    with (output/'events.jsonl').open('w') as f:
        proc=subprocess.Popen(manifest['command'],stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,text=True,env=env,start_new_session=True)
        try:proc.communicate((output/'context.md').read_text(),timeout=limit['wall_seconds'])
        except subprocess.TimeoutExpired:
            from b2d.launch import stop
            stop(proc);raise LabError('Session wall budget exhausted','budget_exhausted')
    events=lines(output/'events.jsonl');usage=[e.get('usage') for e in events if e.get('usage')]
    result={'returncode':proc.returncode,'wall_seconds':time.monotonic()-started,'usage':usage,'cost_usd':None,'answer':read(output/'answer.json') if (output/'answer.json').exists() else None,'accounting_limit':'CLI emits usage after completion; strict token/dollar preemption unavailable, backend must not be enabled where hard caps are required'}
    write(output/'result.json',result);return result
