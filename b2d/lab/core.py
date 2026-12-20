"""Atomic storage, append-only events, immutable inputs and protocol checks."""
import contextlib,fcntl,hashlib,json,os,re,shutil,sqlite3,subprocess,time,uuid
from pathlib import Path
import yaml
PROJECT=Path(__file__).resolve().parents[2]
LAB=PROJECT/'runs/lab'
PROTOCOL=PROJECT/'configs/research/protocol.yaml'
class LabError(RuntimeError):
    def __init__(self,message,kind='invalid_input',retryable=False,next_step='Inspect the named evidence and retry with a new attempt.'):
        super().__init__(message);self.kind=kind;self.retryable=retryable;self.next_step=next_step

def digest(value):
    return hashlib.sha256(value if isinstance(value,bytes) else json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('w') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
def append(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(value,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
def lines(path):return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()] if Path(path).exists() else []
def within(path,base,existing=False):
    p=Path(path).resolve();b=Path(base).resolve()
    if not p.is_relative_to(b) or p==b:raise LabError(f'Path outside allowed child directory: {path}','path_denied')
    if existing and not p.exists():raise FileNotFoundError(p)
    return p
def slug(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name):raise LabError('Invalid study/run name','path_denied')
    return name
def protocol():
    p=yaml.safe_load(PROTOCOL.read_text());lock=read(PROTOCOL.with_suffix('.lock.json'))
    if sha(PROTOCOL)!=lock['sha256']:raise LabError('Protocol drift; create a user-authorized new version','protocol_drift')
    return p
def registry():
    LAB.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(LAB/'registry.sqlite',timeout=30);c.execute('PRAGMA journal_mode=WAL')
    c.executescript('CREATE TABLE IF NOT EXISTS entities(kind TEXT,id TEXT PRIMARY KEY,path TEXT,state TEXT,metadata TEXT);CREATE TABLE IF NOT EXISTS samples(study TEXT,task TEXT,split TEXT,episode INTEGER,condition TEXT,version TEXT,run TEXT,PRIMARY KEY(study,task,split,episode,condition,version));')
    return c
def register(kind,id,path,state,metadata=None):
    with registry() as c:c.execute('INSERT OR REPLACE INTO entities VALUES(?,?,?,?,?)',(kind,id,str(path),state,json.dumps(metadata or {})))
    append(LAB/'events.jsonl',{'time':time.time(),'kind':kind,'id':id,'path':str(path),'state':state,'metadata':metadata or {}})
def entities(kind):
    with registry() as c:return [dict(id=r[0],path=r[1],state=r[2],metadata=json.loads(r[3])) for r in c.execute('SELECT id,path,state,metadata FROM entities WHERE kind=? ORDER BY rowid',(kind,))]
def study_path(name):return LAB/'studies'/slug(name)
def reserve(study,task,split,episodes,condition,version,run,parent=None):
    lo,hi=protocol()['splits'][split]
    if not episodes or any(i<lo or i>hi for i in episodes) or len(set(episodes))!=len(episodes):raise LabError('Sample range or duplicate allocation','split_violation')
    if split in ('official','holdout'):raise LabError('This pilot does not authorize official or blind runs','split_violation')
    with registry() as c:
        for ep in episodes:
            prior_studies=c.execute('SELECT DISTINCT study FROM samples WHERE task=? AND split=? AND episode=?',(str(task),split,ep)).fetchall()
            if any(row[0]!=study for row in prior_studies):raise LabError('Sample already used by another study; allocate a fresh index','duplicate_sample')
            if parent:
                old=c.execute('SELECT run FROM samples WHERE study=? AND task=? AND split=? AND episode=? AND condition=? AND version=?',(study,str(task),split,ep,condition,version)).fetchone()
                if old and old[0]!=parent:raise LabError('Retry parent does not own sample')
                if old:continue
            try:c.execute('INSERT INTO samples VALUES(?,?,?,?,?,?,?)',(study,str(task),split,ep,condition,version,run))
            except sqlite3.IntegrityError:raise LabError('Sample already allocated; explicit parent attempt required','duplicate_sample')
def candidate_spec(candidate, parameters=None):
    candidate=within(candidate,PROJECT/'research/work',True)
    spec=yaml.safe_load((candidate/'candidate.yaml').read_text())
    if spec.get('input_fields')!=['q','rgb','instruction']:
        raise LabError('Candidate input permission mismatch')
    entry=within(candidate/spec['entry'],candidate,True)
    parameters={} if parameters is None else dict(parameters)
    if set(parameters)-set(spec.get('runtime_parameters',[])):
        raise LabError('Undeclared candidate parameter')
    if 'grasp_index' in spec.get('runtime_parameters',[]):
        index=parameters.get('grasp_index',0)
        plans=read(candidate/'mesh_nominal_grasps.json')['plans']
        if type(index) is not int or not 0<=index<len(plans):
            raise LabError('Invalid grasp index')
        parameters['grasp_index']=index
    if 'grasp_objective' in spec.get('runtime_parameters',[]):
        objective=parameters.get('grasp_objective','travel')
        if objective not in ('travel','support'):raise LabError('Invalid grasp objective')
        parameters['grasp_objective']=objective
    return spec,entry,parameters


def snapshot(candidate=None, parameters=None):
    framework=verify_framework()
    proto=protocol()
    paths=[PROJECT/name for name in FRAMEWORK_FILES]
    paths.append(PROJECT/'configs/research/framework.lock.json')
    binding=dict(candidate=None,entry=None,parameters={},protocol_sha256=sha(PROTOCOL),
                 protocol_version=proto['version'],framework_sha256=framework['sha256'],
                 framework_version=framework['version'])
    if candidate:
        candidate=within(candidate,PROJECT/'research/work',True)
        spec,entry,parameters=candidate_spec(candidate,parameters)
        binding.update(candidate=str(candidate.relative_to(PROJECT)),
                       entry=str(entry.relative_to(PROJECT)),parameters=parameters)
        paths.extend(path for path in candidate.rglob('*') if '__pycache__' not in path.parts)
        for name in spec.get('model_resources',[]):
            model=within(PROJECT/name,PROJECT/'data',True)
            paths.append(model)
            if model.suffix=='.urdf':
                import xml.etree.ElementTree as ET
                for mesh in ET.parse(model).getroot().iter('mesh'):
                    paths.append(within(model.parent/mesh.attrib['filename'],PROJECT/'data',True))
    elif parameters:
        raise LabError('Parameters require a candidate')
    mapping={}
    for path in sorted(set(paths)):
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent!=PROJECT.parent):
            raise LabError('Symlinks not allowed in source snapshots')
        if path.is_dir():continue
        if path.suffix in ('.pt','.ckpt','.npz','.hdf5'):
            raise LabError('Weights/data belong in registered artifacts')
        mapping[str(path.relative_to(PROJECT))]=sha(path)
    identity=dict(schema=2,files=mapping,binding=binding)
    key=digest(identity)
    dest=LAB/'artifacts'/key
    if dest.exists():
        verify_snapshot(dest,binding=binding)
        return dest
    stage=LAB/'tmp'/('snapshot_'+uuid.uuid4().hex)
    stage.mkdir(parents=True)
    for name,expected in mapping.items():
        target=stage/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(PROJECT/name,target)
        if sha(target)!=expected:raise LabError('Source changed while sealing snapshot')
    write(stage/'snapshot.json',dict(identity,id=key,candidate=binding['candidate'],
          source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=PROJECT,text=True).strip()))
    dest.parent.mkdir(parents=True,exist_ok=True)
    os.rename(stage,dest)
    for path in dest.rglob('*'):
        if path.is_file():path.chmod(0o444)
    register('artifact',key,dest,'verified',{'retention':'source_evidence','references':1})
    return dest


def verify_snapshot(dest,binding=None):
    dest=Path(dest)
    if dest.is_symlink():raise LabError('Linked snapshot','snapshot_drift')
    manifest=read(dest/'snapshot.json')
    identity={key:manifest[key] for key in ('schema','files','binding')} if manifest.get('schema')==2 else manifest['files']
    if digest(identity)!=manifest['id']:
        raise LabError('Snapshot manifest mismatch','snapshot_drift')
    if binding is not None and manifest.get('binding')!=binding:
        raise LabError('Snapshot execution binding changed','snapshot_drift')
    for name,expected in manifest['files'].items():
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise LabError('Snapshot path escape','snapshot_drift')
        path=within(dest/name,dest,True)
        if any(part.is_symlink() for part in [dest/name,*(dest/name).parents] if part!=dest.parent):
            raise LabError('Linked snapshot input','snapshot_drift')
        if sha(path)!=expected:raise LabError('Snapshot file changed: '+name,'snapshot_drift')
    if manifest.get('schema')==2:
        actual={str(path.relative_to(dest)) for path in dest.rglob('*') if path.is_file() and path.name!='snapshot.json'}
        if actual!=set(manifest['files']):raise LabError('Unlisted snapshot input','snapshot_drift')
        bound=manifest['binding']
        if bound['candidate']:
            entry=within(dest/bound['entry'],dest/bound['candidate'],True)
            if str(entry.relative_to(dest)) not in manifest['files']:raise LabError('Unsealed entry','snapshot_drift')
    return manifest

def verify_official(root):
    up=Path(root)/'Bench2Dex';p=protocol()
    actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=up,text=True).strip()
    diff=subprocess.check_output(['git','diff'],cwd=up)
    expected=read(PROJECT/'configs/research/official.lock.json')
    if actual!=p['upstream_sha'] or digest(diff)!=expected['diff_sha256']:raise LabError('Official checkout or existing patch changed','upstream_drift')
    for name,h in expected['files'].items():
        if sha(up/name)!=h:raise LabError('Official file changed: '+name,'upstream_drift')
    return expected

FRAMEWORK_FILES = (
    'b2d/__init__.py','b2d/control.py','b2d/launch.py','b2d/remote.py',
    'b2d/runtime_audit.py','b2d/fetch.py','b2d/video.py','b2d/doctor.py',
    'b2d/policies/__init__.py','b2d/policies/custom.py',
    'b2d/lab/__init__.py','b2d/lab/__main__.py','b2d/lab/act_adapter.py',
    'b2d/lab/core.py','b2d/lab/data.py','b2d/lab/evaluation.py','b2d/lab/geometry.py',
    'b2d/lab/rl.py','b2d/lab/report.py','b2d/lab/runner.py','b2d/lab/service.py',
    'b2d/lab/sessions.py','b2d/lab/skills.py','b2d/lab/storage.py',
    'b2d/lab/stress.py','b2d/lab/workflow.py',
    'b2d/lab/golf27/__init__.py','b2d/lab/golf27/__main__.py',
    'b2d/lab/golf27/auto.py','b2d/lab/golf27/state.py','b2d/lab/golf27/stop_policy.py',
    'b2d/lab/golf27/runner.py','b2d/lab/golf27/service.py','b2d/lab/golf27/current.py',
    'b2d/lab/golf27/review.py','b2d/lab/golf27/decisions.py','b2d/lab/golf27/audit.py',
    'b2d/lab/golf27/joints.py','b2d/lab/golf27/signals.py','b2d/lab/golf27/geometry.py',
    'b2d/lab/golf27/segment_analysis.py',
    'configs/research/protocol.yaml','configs/research/protocol.lock.json',
    'configs/research/official.lock.json','configs/research/prompts/common.md',
    'configs/tasks/27.json','configs/tasks/12.json','configs/tasks/34.json',
)


def verify_framework():
    lock=PROJECT/'configs/research/framework.lock.json'
    if not lock.is_file():raise LabError('Missing framework lock','framework_drift')
    manifest=read(lock)
    if set(manifest['files'])!=set(FRAMEWORK_FILES):
        raise LabError('Framework dependency coverage mismatch','framework_drift')
    for name,expected in manifest['files'].items():
        path=within(PROJECT/name,PROJECT,True)
        if path.is_symlink() or sha(path)!=expected:
            raise LabError('Framework drift: '+name,'framework_drift')
    return {'state':'frozen','version':manifest['version'],'sha256':sha(lock),'files':len(manifest['files'])}
