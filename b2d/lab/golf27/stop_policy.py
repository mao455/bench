"""The earliest authorized deadline governs admission, waiting and dispatch."""
import time
from b2d.lab.core import read, LabError
from .state import SP


def constrain(original,record=None):
    if record is None:
        path=SP/'stop_before_midnight.json'
        record=read(path) if path.exists() else {}
    if record and record.get('authorization_id')!=original['authorization_id']:
        raise LabError('Stop instruction belongs to another authorization')
    if original.get('deadline') is None:raise LabError('Missing fixed authorization deadline')
    deadline=min(float(original['deadline']),float(record.get('simulation_dispatch_deadline_epoch',original['deadline'])))
    return dict(original,deadline=deadline,remaining_wall_s=max(0,deadline-time.time()),
        per_run_seconds=min(900,original['per_run_seconds']),original_deadline=original['deadline'],
        stop_source='stop_before_midnight.json' if record else 'authorization.json')


def admit_batch(original,count,record=None):
    bounded=constrain(original,record)
    if bounded['remaining_wall_s']<count*(bounded['per_run_seconds']+60)+180:
        raise LabError('Insufficient time for batch and harvest before the effective stop')
    return bounded
