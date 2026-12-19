"""New-study append-only decisions; old registration/worker chain remains frozen."""
import contextlib,fcntl
from b2d.lab.core import read,write,append,digest,sha
from .audit import SP,OLD
from .research_loop import validate_abandonment
from .problems import validate_selection

@contextlib.contextmanager
def mutex():
    with (SP/'ledger.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield

def budget():
    a=read(SP/'authorization.json')
    return dict(simulation_authorized=a['simulation_authorized'],simulation_budget=a['simulation_budget'],clock_started_at=a['clock_started_at'],training=0,old_window_reopened=False)

def require_simulation_budget():
    if not budget()['simulation_authorized']:raise PermissionError('handoff27 has no new user-authorized simulation budget; offline work only')
    # A future separately authorized integration must use the frozen reserve/RPC/worker chain.
    raise PermissionError('No simulator entry is implemented in this offline-only revision')

def select(spec,records):
    validate_abandonment(spec);proof=validate_selection(spec,records)
    receipt=dict(spec=spec,discovery=proof,simulation_authorized=False,evidence_snapshot=digest(records))
    frozen=SP/'evidence_snapshots'/f'{digest(records)}.json'
    frozen.parent.mkdir(exist_ok=True)
    if frozen.exists():
        if digest(read(frozen))!=digest(records):raise ValueError('Frozen evidence corruption')
    else:write(frozen,records)
    with mutex():
        p=SP/'selections'/f'{spec["id"]}.json'
        if p.exists():
            if read(p)!=receipt:raise ValueError('Immutable selection already exists')
            return receipt
        p.parent.mkdir(exist_ok=True);write(p,receipt);append(SP/'selections.jsonl',receipt)
    return receipt

def record_batch(batch,payload,old_judgments):
    """Exactly one update for a given batch+input snapshot; no parallel hand-written ledger."""
    value=dict(batch=batch,derived=payload,original_judgments=old_judgments,input_digest=digest([payload,old_judgments]))
    with mutex():
        p=SP/'batch_reviews'/f'{batch}.json';p.parent.mkdir(exist_ok=True)
        if p.exists():
            if read(p)!=value:raise ValueError('Evidence changed: register an explicit new revision instead of overwriting the batch')
            return value
        write(p,value);append(SP/'evidence_updates.jsonl',value)
    return value
