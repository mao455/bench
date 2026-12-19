"""A tighter user-requested stop never rewrites the original authorization clock."""
import time
from b2d.lab.core import read,LabError
from .state import SP


def constrain(original,record=None):
    record=read(SP/'stop_before_midnight.json') if record is None else record
    if record.get('authorization_id')!=original['authorization_id']:raise LabError('Stop instruction belongs to another authorization')
    original_deadline=original['deadline']
    if original_deadline is None:original_deadline=time.time()+original['max_wall_seconds']
    deadline=min(float(original_deadline),float(record['simulation_dispatch_deadline_epoch']))
    return dict(original,deadline=deadline,remaining_wall_s=deadline-time.time(),per_run_seconds=min(900,original['per_run_seconds']),original_deadline=original['deadline'],stop_source='stop_before_midnight.json')


def admit_batch(original,count,record=None):
    bounded=constrain(original,record)
    if bounded['remaining_wall_s']<count*(bounded['per_run_seconds']+60)+180:raise LabError('Insufficient time for the batch and harvest before the requested stop')
    return bounded
