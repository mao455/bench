"""Resource guard and conservative exact-file garbage collector."""
import os,shutil,time
from pathlib import Path
import psutil
from .core import *
def heartbeat(dest=None,projected_bytes=0):
    d=shutil.disk_usage(LAB);v=os.statvfs(LAB);p=protocol()['storage'];remaining=d.free-projected_bytes
    status='pause' if remaining<max(p['pause_bytes'],d.total*p['pause_fraction']) else 'warning' if remaining<max(p['warning_bytes'],d.total*p['warning_fraction']) else 'ok'
    gpu=subprocess.run(['nvidia-smi','--query-gpu=memory.used,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True).stdout.strip()
    r={'time':time.time(),'free_bytes':d.free,'total_bytes':d.total,'projected_bytes':projected_bytes,'inodes_free':v.f_favail,'device':os.stat(LAB).st_dev,'status':status,'gpu':gpu,'pid':os.getpid()}
    if dest:append(Path(dest)/'heartbeats.jsonl',r)
    return r
def disposable(path,reason):
    p=within(path,LAB/'tmp',True)
    register('disposable',digest(str(p)),p,'disposable',{'sha256':sha(p),'reason':reason,'references':0,'expires':time.time(),'retention':False})
def gc(apply=False):
    result=[]
    for row in entities('disposable'):
        p=Path(row['path']);m=row['metadata'];reason=None
        try:
            within(p,LAB/'tmp',True)
            if p.is_symlink() or p.stat().st_nlink!=1:reason='links'
            elif row['state']!='disposable' or m.get('references') or m.get('retention') or m.get('expires',float('inf'))>time.time():reason='retained'
            elif sha(p)!=m['sha256']:reason='hash_changed'
            else:
                for proc in psutil.process_iter():
                    try:
                        if any(Path(f.path).resolve()==p.resolve() for f in proc.open_files()):reason='active_open_file';break
                    except (psutil.AccessDenied,psutil.NoSuchProcess):continue
                for run in entities('run'):
                    if run['state'] in ('starting','running') and p.is_relative_to(Path(run['path'])):reason='active_lease'
            size=p.stat().st_size
        except (FileNotFoundError,LabError):reason='missing_or_outside';size=0
        record={'path':str(p),'bytes':size,'eligible':reason is None,'reason':reason or m['reason'],'deleted':False}
        if apply and reason is None:
            q=LAB/'quarantine'/row['id'];q.parent.mkdir(parents=True,exist_ok=True);p.rename(q)
            if sha(q)!=m['sha256']:raise LabError('Quarantine verification failed')
            q.unlink();record['deleted']=True;register('disposable',row['id'],p,'deleted',m)
        result.append(record)
    report={'dry_run':not apply,'files':result,'released_bytes':sum(r['bytes'] for r in result if r['deleted'])}
    append(LAB/'gc.jsonl',{'time':time.time(),**report});return report


def live_pids(run):
    import psutil
    p=Path(run)/'status.json'
    if not p.exists():return []
    s=read(p);out=[]
    for key in ('owner_pid','server_pid','simulator_pid'):
        pid=s.get(key)
        if not pid:continue
        try:
            proc=psutil.Process(pid)
            expected=s.get(key.replace('_pid','_created_at'));created=proc.create_time();bound=abs(created-expected)<.001 if expected is not None else created>=s.get('started',0)-5
            if bound and proc.is_running() and proc.status()!=psutil.STATUS_ZOMBIE:out.append(pid)
        except psutil.NoSuchProcess:pass
    return out
