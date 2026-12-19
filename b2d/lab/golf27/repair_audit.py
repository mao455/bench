"""Explicit post-run repair of missing Path import; no control or score changes."""
from b2d.lab.core import *
from .state import SP
from .signals_v2 import extract
from .audit import audit_record
from .postprocess import process

def repair(cid):
 c=read(SP/'cards'/f'{cid}.json');score=next(r for r in lines(SP/'results.jsonl') if r['card_id']==cid);dest=SP/'records'/f'golf27_{cid}.json'
 if dest.exists() and read(dest).get('status')!='audit_error':return read(dest)
 if dest.exists():
  old=read(dest);write(SP/'audit_errors'/f'{cid}_{sha(dest)[:12]}.json',old)
 extract(LAB/'runs'/c['run_id'],c['episodes'][0])
 r=audit_record(dict(card=cid,study='golf27',run=c['run_id'],layout=c['episodes'][0],aliases=[cid],registration=c,score=score));process(r)
 write(SP/'audit_repairs'/f'{cid}.json',dict(reason='signals.py missing Path import',original_score_sha256=digest(score),repaired_record_sha256=sha(dest),code_sha256=sha(PROJECT/'b2d/lab/golf27/signals_v2.py')))
 return r
if __name__=='__main__':
 import sys
 for cid in sys.argv[1:]:
  r=repair(cid);print(cid,r['status'],r.get('confirmations'),r.get('joint_event_success'),r.get('joint60_data',{}).get('first_formal'))
