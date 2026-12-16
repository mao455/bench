"""Study state, preregistration, prompt delivery and bounded session adapters."""
import json,shutil,subprocess,time
from pathlib import Path
from .core import *
from .runner import execute,run_plan

def init(name='first27',task='27',profile='pilot'):
    p=study_path(name)
    if (p/'study.json').exists():return read(p/'study.json')
    p.mkdir(parents=True,exist_ok=True)
    card={'id':name,'task':str(task),'profile':profile,'question':'Can prospective code-grounded hypotheses improve failure discovery and recovery at equal budget?','independent_variable':'workflow','levels':['F','H','B'],'controls':['same P0','same tools','same legal inputs','same budgets','same starting evidence'],'primary_endpoint':'independent full-task SR after freeze; NOT estimated by this single-session pilot','secondary_endpoints':['strict SR','LSCR','prediction confusion','recovery','regression','resource cost'],'exclusion_and_retry':'Failures remain; hardware retries require linked attempts. Unknown never passes.','stop_rule':'pilot: 21 full development episodes maximum; RL <=1024 actual decisions including evaluation; no holdout or official evaluations','split_hash':digest(protocol()['splits']),'budgets':protocol()['budgets'],'repeats':1,'formal_repeats_required':3,'session_mode':'single_session','model_actual_id':None,'reasoning_effort_actual':None,'token_usage':None,'condition_run':'B','F_H_status':'offline fixtures only','protocol_sha256':sha(PROTOCOL),'state':'initialized'}
    with registry() as c:
        card['samples']={}
        for split in ('preflight','p0','probe','paired','validation','train'):
            used=c.execute('SELECT MAX(episode) FROM samples WHERE task=? AND split=?',(str(task),split)).fetchone()[0]
            lo,hi=protocol()['splits'][split];start=max(lo,used+1 if used is not None else lo)
            if start>hi:raise LabError('Split exhausted; new user-authorized namespace required','budget_exhausted')
            card['samples'][split]=start
    write(p/'study.json',card);shutil.copy2(PROTOCOL,p/'protocol.yaml');write(p/'state.json',{'stage':'A','completed':{},'created':time.time()});register('study',name,p,'initialized',card)
    write(p/'task.json',{'task':task,'description':'Place ping-pong, golf, mini soccer, tennis in order','required_final':'All retained stably in box','no_order_relaxation':True})
    write(p/'skills.json',{'skills':[{'id':'reach','goal':'approach first object with feasible downstream grasp'},{'id':'grasp','goal':'stable hold supporting transport'},{'id':'transport','goal':'reach receptacle without losing hold'},{'id':'place','goal':'stable entry supporting next object'}],'implemented_baseline':'official ACT with pretrained prior; no handcoded object answers'})
    write(p/'p0.lock',{'policy':'official ACT','weights':'data/policy_ckpt/27/multi_ur5_wuji_with_flange/act/policy_best.ckpt','prior':'official pretrained ACT','sha256':sha(PROJECT/'data/policy_ckpt/27/multi_ur5_wuji_with_flange/act/policy_best.ckpt'),'stats_sha256':sha(PROJECT/'data/policy_ckpt/27/multi_ur5_wuji_with_flange/act/dataset_stats.pkl'),'changes':'none'})
    return card

def study_plan(name):
    card=read(study_path(name)/'study.json')
    return {'study':card,'tasks':[run_plan(task=t,policy='act',start=card.get('samples',{}).get('p0',1101),split='p0') for t in ('27','34','12')],'pilot_sequence':['40-step hold/RPC/action preflight on 1001','P0 official ACT full episode 1101','B evidence review and optional bounded probes','RL 128 real decisions; checkpoint; resume 128; frozen eval 64'],'not_scheduled':['12/34 execution','official 1-50','blind holdout','paid model sessions']}

def preregister(name,card):
    required={'id','function','expression','purpose','assumption','competing_explanations','preconditions','postconditions','handoff','feature','units','threshold_basis','uncertainty','window','falsifier','variable','control'}
    if not required.issubset(card):raise LabError('Hypothesis missing fields: '+str(required-set(card)))
    p=study_path(name)/'hypotheses'/slug(card['id']);p.mkdir(parents=True,exist_ok=True)
    if (p/'hypothesis.json').exists():raise LabError('Prediction immutable; register a new version')
    value={**card,'created':time.time(),'hash':digest(card)};write(p/'hypothesis.json',value);(p/'hypothesis.json').chmod(0o444)
    return value

def pipeline(name):
    sp=study_path(name);state=read(sp/'state.json');allocation=read(sp/'study.json').get('samples',{'preflight':1001,'p0':1101,'train':4001})
    if not (sp/'hypotheses/act_temporal_v1/hypothesis.json').exists():
        preregister(name,{'id':'act_temporal_v1','function':'policy/ACT/act_policy.py::ACT.get_action','expression':'temporal aggregation of overlapping predicted action chunks','purpose':'smooth commands while transport remains executable','assumption':'history-conditioned averaging remains appropriate after contact/view changes','competing_explanations':['visual localization failure','grasp model not suitable','joint tracking delay','native task distribution shift'],'preconditions':'ACT reaches visible first-object approach','postconditions':'first object stable in box within official horizon','handoff':'object remains available for controlled grasp and transport','feature':'max prior command minus measured q; camera provenance; earliest stage','units':'rad, policy tick','threshold_basis':'0.15 rad +/-0.02 is an engineering diagnostic, not learned grasp boundary','uncertainty':.02,'window':'one tick tracking; full 1190-step first-entry outcome','falsifier':'tracking diagnostic predicts pass but first grasp still fails, or high tracking residual yet success','variable':'new native Full layouts only in initial baseline','control':'unchanged ACT weights and temporal aggregation','status':'candidate hypothesis; no asserted success domain'})
    def stage(label,kwargs):
        if label in state['completed']:return state['completed'][label]
        result=execute(study=name,**kwargs);state['completed'][label]=result;state['stage']=label;write(sp/'state.json',state);return result
    pre=stage('preflight',dict(policy='hold',split='preflight',start=allocation['preflight'],steps=40))
    base=stage('p0',dict(policy='act',split='p0',start=allocation['p0']))
    # Main-task failure never blocks the independent training infrastructure check.
    a=stage('rl_train',dict(policy='candidate',split='train',start=allocation['train'],steps=128,train='train'))
    if a['state']=='completed' and (Path(a['path'])/'train/latest.json').exists():
        ckpt=read(Path(a['path'])/'train/latest.json')['path']
        b=stage('rl_resume',dict(policy='candidate',split='train',start=allocation['train']+1,steps=128,train='train',checkpoint=ckpt))
        if b['state']=='completed':
            ckpt=read(Path(b['path'])/'train/latest.json')['path']
            stage('rl_eval',dict(policy='candidate',split='train',start=allocation['train']+2,steps=64,train='eval',checkpoint=ckpt))
    state['stage']='development_review';write(sp/'state.json',state)
    recipe=sp/'continuation.json'
    if recipe.exists():
        for item in read(recipe)['runs']:
            label=item['label']
            if label not in state['completed']:
                kwargs=item['arguments'];result=execute(study=name,**kwargs);state['completed'][label]=result;write(sp/'state.json',state)
    return state

def stage_fixture(condition,root):
    if condition not in ('F','H','B'):raise ValueError(condition)
    p=Path(root)/condition;p.mkdir(parents=True,exist_ok=True)
    state={'mode':'offline_fixture','condition':condition,'stage':'A','history':[]}
    for stage in 'ABCDE':
        state['stage']=stage;state['history'].append({'stage':stage,'result':'fixture only','time':time.time()});write(p/'state.json',state)
        state=read(p/'state.json')
    return state

def session_plan(role,workdir,context,model='gpt-6-astra',limits=None):
    limits=limits or {};enabled=all(limits.get(k,0)>0 for k in ('calls','tokens','cost_usd'))
    return {'mode':'independent_codex','enabled':enabled,'model':model,'reasoning_effort':limits.get('reasoning_effort'),'context_sha256':digest(context),'command':['codex','exec','--json','--sandbox','read-only' if role in ('predict','review') else 'workspace-write','--model',model,'--cd',str(workdir),'-'],'limits':limits,'actual_usage':None,'note':'Disabled by default. Outer scheduler must enforce paid-call limits; no nested calls.'}
