"""Recompute old denominators and raw bounded joints without writing old evidence."""
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np,h5py
from b2d.lab.core import LAB,read,lines,write,sha
from .state import SP
from .joints import audit
from b2d.lab.reach27.review import retained_ordered_count

def main():
    old=LAB/'studies/reach27';rows=lines(old/'episodes.jsonl');out=[];seen=set()
    for row in rows:
        key=(row['run'],row['episode'])
        if key in seen:continue
        seen.add(key);run=LAB/'runs'/key[0];ep=key[1];summary=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {};native=next((x for x in summary.get('episodes',[]) if x['episode']==ep),{});events=native.get('strict_audit',{}).get('events',[])
        try:
            j=audit(run,ep,read(run/'status.json').get('state') in ('completed','executed'));small={k:{field:val for field,val in j[k].items() if field!='joints'} for k in ['J400','Jfull']};bad=[x for x in j['Jfull']['joints'] if x['frames_outside']];small['violating_joints']=bad;small['source_sha256']=j['source_sha256']
        except Exception as error:small=dict(J400={'status':'unknown'},Jfull={'status':'unknown'},error=repr(error))
        out.append(dict(**row,recomputed=small,raw_strict_status=native.get('strict_status','unknown'),raw_native=native.get('native_success'),raw_retained_stages=retained_ordered_count(events) if events else None,missing_raw=not bool(native),raw_event_starts=[e.get('first_stable_start') for e in events]))
    full=[r for r in out if r['steps']==1190];qm=[r for r in full if r['Q1_and_M']];allqm=[r for r in out if r['Q1_and_M']]
    counts=dict(full_allocated_attempt_rows=len(full),full_independent_layouts=len({r['episode'] for r in full}),full_missing_raw=sum(r['missing_raw'] for r in full),full_Q1_M=len(qm),max_ordered=dict(Counter(r.get('ordered_stages') for r in qm)),final_retained=dict(Counter(r['raw_retained_stages'] for r in qm)),all_Q1_M=len(allqm),Q1_M_first400_over005=sum(r['recomputed']['J400'].get('max_excess_rad',0)>.005 for r in allqm),Q1_M_full_over005=sum(r['recomputed']['Jfull'].get('max_excess_rad',0)>.005 for r in allqm))
    write(SP/'historical_audit.json',dict(counts=counts,rows=out,scope='read-only source HDF and existing raw score summaries; no new simulations; missing native source unknown'));print(counts)
if __name__=='__main__':main()
