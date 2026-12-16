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
def snapshot(candidate=None):
    paths=list((PROJECT/'b2d').rglob('*.py'))+list((PROJECT/'configs/research').rglob('*'))+list((PROJECT/'docs/research').rglob('*.md'))+list((PROJECT/'tests/research').rglob('*.py'))+[PROJECT/'pyproject.toml',PROJECT/'AGENTS.md',PROJECT/'README.md']
    if candidate:
        c=within(candidate,PROJECT/'research/work',True)
        if not c.is_dir():raise LabError('Candidate must be a directory')
        paths+=list(c.rglob('*'))
    mapping={}
    for p in paths:
        if p.is_symlink():raise LabError('Symlinks not allowed in source snapshots')
        if not p.is_file() or '__pycache__' in p.parts:continue
        if p.suffix in ('.pt','.ckpt','.npz','.hdf5'):raise LabError('Weights/data belong in registered artifacts')
        mapping[str(p.relative_to(PROJECT))]=sha(p)
    key=digest(mapping);dest=LAB/'artifacts'/key
    if dest.exists():verify_snapshot(dest);return dest
    stage=LAB/'tmp'/('snapshot_'+uuid.uuid4().hex);stage.mkdir(parents=True)
    for name in mapping:
        target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(PROJECT/name,target)
    (stage/'worktree.diff').write_text(subprocess.check_output(['git','diff','HEAD'],cwd=PROJECT,text=True))
    write(stage/'snapshot.json',{'id':key,'files':mapping,'candidate':str(Path(candidate).resolve().relative_to(PROJECT)) if candidate else None})
    dest.parent.mkdir(parents=True,exist_ok=True);os.rename(stage,dest)
    for p in dest.rglob('*'):
        if p.is_file():p.chmod(0o444)
    register('artifact',key,dest,'verified',{'retention':'source_evidence','references':1})
    return dest
def verify_snapshot(dest):
    m=read(Path(dest)/'snapshot.json')
    if digest(m['files'])!=m['id']:raise LabError('Snapshot manifest mismatch','snapshot_drift')
    for n,h in m['files'].items():
        if sha(within(Path(dest)/n,dest,True))!=h:raise LabError('Snapshot file changed: '+n,'snapshot_drift')
    return m

def verify_official(root):
    up=Path(root)/'Bench2Dex';p=protocol()
    actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=up,text=True).strip()
    diff=subprocess.check_output(['git','diff'],cwd=up)
    expected=read(PROJECT/'configs/research/official.lock.json')
    if actual!=p['upstream_sha'] or digest(diff)!=expected['diff_sha256']:raise LabError('Official checkout or existing patch changed','upstream_drift')
    for name,h in expected['files'].items():
        if sha(up/name)!=h:raise LabError('Official file changed: '+name,'upstream_drift')
    return expected

def verify_framework():
    lock=PROJECT/'configs/research/framework.lock.json'
    if not lock.exists():return {'state':'bootstrap_unfrozen'}
    m=read(lock)
    for name,h in m['files'].items():
        if sha(PROJECT/name)!=h:raise LabError('Framework drift: '+name,'framework_drift')
    return {'state':'frozen','version':m['version'],'sha256':sha(lock),'files':len(m['files'])}
