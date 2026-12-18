"""Serial pre-registered batch; never allocates, trains or selects autonomously."""
import sys,time
from .runner import execute
from .state import SP,unfinished,live_pids
from b2d.lab.core import LAB,read,append
for cid in sys.argv[1:]:
 c=read(SP/'cards'/f'{cid}.json')
 # An independently started predecessor may still own the one worker lease.
 order=read(SP/'selections'/f'{c["selection"]}.json')['order']
 result=execute(cid);print(cid,result,flush=True)
 append(SP/'batch_receipts.jsonl',dict(card=cid,result=result,time=time.time()))
