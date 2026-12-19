"""Repeatable serial execution/recovery of registered work, never an autonomous researcher."""
import argparse,fcntl,time,json,os
from b2d.lab.core import LAB,read,write,lines,LabError
from .state import SP,budget,live_pids
from .current import mark
from .current_v3 import update
from .stop_policy import constrain

def worker_free():
    with (LAB/'worker.lock').open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);return True
        except BlockingIOError:return False

def resume():
    with (SP/'serial_driver.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('An existing serial driver is active')
        mark('serial_driver_started',pid=os.getpid())
        while True:
            update();cards=lines(SP/'experiments.jsonl');done={r['card_id'] for r in lines(SP/'results.jsonl')};pending=[c for c in cards if c['id'] not in done]
            bound=constrain(budget())
            if not worker_free():
                if bound['remaining_wall_s']<=0:mark('serial_driver_stopped',reason='deadline_waiting_for_worker');return
                time.sleep(min(15,bound['remaining_wall_s']));continue
            if not pending:break
            c=pending[0]
            if live_pids(LAB/'runs'/c['run_id']):time.sleep(15);continue
            if (LAB/'runs'/c['run_id']).exists():
                from .auto_review_v2 import harvest
                harvest(c['id']);update();continue
            if bound['remaining_wall_s']<bound['per_run_seconds']+120:mark('serial_driver_stopped',reason='budget');return
            mark('run_dispatch',card=c['id'],batch=c['batch'])
            if c['batch']=='G001':
                from .runner import execute
            else:
                from .auto_runner_v3 import execute
            execute(c['id']);mark('run_harvest_returned',card=c['id'],batch=c['batch']);update()
        for path in sorted((SP/'batches').glob('*.json')):
            batch=read(path)
            if batch['id']=='G001':
                from .repair_audit import repair
                for c in batch['cards']:repair(c['id'])
                from .h001_review_v2 import update_batch
                update_batch('G001')
                from .auto_state import import_h001
                import_h001()
            else:
                from .auto_review_v2 import update_batch
                update_batch(batch['id'])
        mark('serial_driver_idle',reason='registered_work_complete_requires_research_decision');update();print('REGISTERED_WORK_COMPLETE',flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('op',choices=['resume','current','register','review']);p.add_argument('value',nargs='?');a=p.parse_args()
    if a.op=='resume':resume()
    elif a.op=='current':print(json.dumps(update(),ensure_ascii=False))
    elif a.op=='register':
        from .auto_state import register_plan
        print(json.dumps(register_plan(a.value),ensure_ascii=False))
    else:
        from .auto_review_v2 import update_batch
        print(json.dumps(update_batch(a.value),ensure_ascii=False))


if __name__ == "__main__":
    main()
