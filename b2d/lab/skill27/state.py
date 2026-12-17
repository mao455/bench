"""One persistent study and wall clock; branch pauses never stop development."""
from datetime import datetime
from b2d.lab.core import *
SP=study_path('skill27')
def init():
    if (SP/'study.json').exists(): return read(SP/'study.json')
    boot=read(SP/'session_start.json'); start=datetime.fromisoformat(boot['started_at']).timestamp()
    card=dict(id='skill27',condition='B',rep='rep1',created=start,deadline=start+28800,max_attempts=180,max_training_steps=60000,H=360,observation=40,protocol_sha256=sha(PROTOCOL),initial_head=boot['head'])
    write(SP/'study.json',card)
    write(SP/'state.json',dict(stage='first_ball_development',first_ball_passed=False,terminal_validation=False,next_command='python -m b2d.lab.skill27 run S001',goal='第一球入箱、释放、撤手、留箱；缺新对照与独立交付',counterexample='历史reobserve重见后无交付；新证据待采集',difference='H_TIMING:独立闭环保持改善；H_GEOMETRY:接近/手型错误持续逃逸',next_action='先P0与同版本A/A量测漂移；随后独立闭环抓取',decision='到达后失持→改承托/闭合；接近前失配→修感知/执行',best='无新证据，下一局采集'))
    register('study','skill27',SP,'active',card);return card

def terminal_admission(state):
    if not state.get('first_ball_passed') or not state.get('later_skills_executed') or state.get('recent_six_strict_successes',0)<4 or not state.get('no_better_development'):
        raise LabError('终测未获准；继续首球或当前球开发：python -m b2d.lab.skill27 next','development_required')

def budget_check(study,split,episodes,steps):
    if study!='skill27': raise LabError('Only skill27 authorized')
    if split not in ('p0','probe','paired','train','validation'): raise LabError('Unauthorized split')
    card=read(SP/'study.json'); state=read(SP/'state.json')
    runs=[r for r in entities('run') if r['metadata'].get('study')==study]
    used=sum(r['metadata'].get('allocated_episodes',0) for r in runs if r['metadata'].get('split')!='train')
    trained=sum(r['metadata'].get('allocated_steps',0) for r in runs if r['metadata'].get('split')=='train')
    left=card['deadline']-time.time()
    if episodes and left<=0:raise LabError('Eight-hour wall budget exhausted','budget_exhausted')
    if split=='train':
        if trained+episodes*(steps or 1190)>60000:raise LabError('Training cap','budget_exhausted')
    elif used+episodes>180:raise LabError('180-attempt cap','budget_exhausted')
    if episodes and state.get('terminal_validation') and split!='validation':raise LabError('No development after qualified final validation')
    if episodes and split=='validation':
        terminal_admission(state)
        if not (SP/'validation.json').exists():raise LabError('Preregister one complete terminal validation first')
    return dict(nontrain_reserved=used,remaining_attempts=180-used,train_decisions_reserved=trained,training_remaining=60000-trained,remaining_wall_s=left)

def verify_tools():
    p=PROJECT/'configs/research/skill27/tools.lock.json';m=read(p)
    for n,h in m['files'].items():
        if sha(PROJECT/n)!=h:raise LabError('skill27 tool drift: '+n)
    return dict(version=m['version'],sha256=sha(p))
