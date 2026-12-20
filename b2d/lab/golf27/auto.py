"""One serial executor for authorized, already registered work."""
import argparse, fcntl, json, os, time
from b2d.lab.core import LAB, LabError, lines, slug
from .state import SP, LEGACY_SP, authorization, budget, live_pids
from .stop_policy import constrain
from .current import mark, update


def worker_free():
    with (LAB/'worker.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return False
        return True


def resume():
    authorization()
    with (SP/'serial_driver.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('Existing serial driver owns the lease')
        mark('serial_driver_started',pid=os.getpid())
        while True:
            from .review import harvest, harvest_complete, update_batch, repair_missing_history
            repair_missing_history()
            cards=lines(SP/'experiments.jsonl');done={row['card_id'] for row in lines(SP/'results.jsonl')}
            pending=[card for card in cards if card['id'] not in done or not harvest_complete(card)]
            bounded=constrain(budget())
            if not worker_free():
                if bounded['remaining_wall_s']<=0:
                    mark('serial_driver_stopped',reason='deadline_waiting_for_worker');return
                time.sleep(min(15,bounded['remaining_wall_s']));continue
            if not pending:
                for batch in dict.fromkeys(card['batch'] for card in cards):update_batch(batch)
                break
            card=pending[0];run=LAB/'runs'/card['run_id']
            if live_pids(run):
                if bounded['remaining_wall_s']<=0:return
                time.sleep(min(15,bounded['remaining_wall_s']));continue
            if card['id'] in done or run.exists():
                harvest(card['id'])
                if not harvest_complete(card):
                    mark('serial_driver_stopped',reason='audit_incomplete',card=card['id']);return
                continue
            if bounded['remaining_wall_s']<bounded['per_run_seconds']+120:
                mark('serial_driver_stopped',reason='budget');return
            from .runner import execute
            execute(card['id'])
        mark('serial_driver_idle',reason='registered_work_complete_requires_research_decision')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='op')
    current=sub.add_parser('current');current.add_argument('--session');current.add_argument('--publish',action='store_true')
    sub.add_parser('resume')
    register=sub.add_parser('register');register.add_argument('plan')
    review=sub.add_parser('review');review.add_argument('batch')
    arguments=parser.parse_args(argv)
    if arguments.op is None:parser.print_help();return
    if arguments.op=='current':
        root=LEGACY_SP/'sessions'/slug(arguments.session) if arguments.session else SP
        result=update(publish=arguments.publish,root=root)
    elif arguments.op=='resume':return resume()
    elif arguments.op=='register':
        from .state import register_plan
        result=register_plan(arguments.plan)
    else:
        from .review import update_batch
        result=update_batch(arguments.batch)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
