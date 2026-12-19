"""Shared observer-domain function on the complete frozen historical proposals."""
import sys
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
    root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1';sys.path.insert(0,str(root));from raised_identity_v3 import admit
    source=SP/'observer_coverage.json';previous=read(source);rows=[]
    for row in previous['rows']:
        candidates,report=admit(row['candidates'],row['report'])
        indices=[next(i for i,c in enumerate(row['candidates']) if c is x) for x in candidates]
        errors=[row['offline_errors_m'][i] for i in indices]
        rows.append(dict(card=row['card'],tick=row['tick'],input_kind=row['input_kind'],candidates=candidates,report=report,offline_errors_m=errors))
    unique=[r for r in rows if r['report']['domain']=='unique_supported_hypothesis'];bad=[r for r in unique if r['offline_errors_m'][0]>.018]
    result=dict(source_sha256=sha(source),function_sha256=sha(root/'raised_identity_v3.py'),camera_domain_sha256=sha(root/'camera_domain.py'),rows=rows,unique_rows=len(unique),unique_cards=len({r['card'] for r in unique}),large_error_unique_rows=len(bad),simulation_calls=0,scope='identical recorded detector proposals, shared production-domain prototype; labels retained only after admission; no control or independent-validation claim')
    write(SP/'observer_domain_replay.json',result)
    print({k:v for k,v in result.items() if k!='rows'})
    for row in bad:print('remaining_counterexample',row['card'],row['tick'],row['offline_errors_m'])

if __name__=='__main__':main()
