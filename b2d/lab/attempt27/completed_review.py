"""Small current receipts; original experiment and result ledgers stay immutable."""
from collections import Counter
from b2d.lab.core import read,write,lines,sha
from .state import SP,status
from .qualification import locked_blocks_result

def main():
 cards={c['id']:c for c in lines(SP/'experiments.jsonl')};scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
 assessment=locked_blocks_result(read(SP/'S009_locked_blocks.json'),cards,scores)
 assessment['result_ledger_sha256']=sha(SP/'results.jsonl');write(SP/'S009_completed_assessment.json',assessment)
 details=[]
 for cid in ['A060','A061']:
  d=read(SP/f'preparation_exit_v1_{cid}_divergence.json');s=read(SP/f'{cid}_safety_execution_review.json');events=d.get('events',[])
  details.append(dict(card=cid,actual_new_command=d['actual_offline_command_divergence'],first_tick=d['first_tick'],candidate_reconstruction_error_rad=d['maximum_candidate_reconstruction_error_rad'],parent_reconstruction_error_rad=d['maximum_parent_reconstruction_error_rad'],preparation_decisions=dict(Counter(e.get('decision') for e in events)),maximum_observed_window=max((e.get('window_samples',0) for e in events),default=0),physical60=s['physical60'],earliest_numerical=min((o for o in s['onsets'] if o['band']=='numerical'),key=lambda o:o['step'],default=None),earliest_diagnostic=min((o for o in s['onsets'] if o['band']=='diagnostic'),key=lambda o:o['step'],default=None)))
 pairs=[]
 for a,b in [('A059','A060'),('A062','A061')]:
  d=read(SP/f'{a}_{b}_prefix_review.json');pairs.append({k:d[k] for k in ['a','b','first_command_difference_rad003','first_q_difference_rad003','attribution_scope']})
 out=dict(complete=all(cid in scores for cid in ['A059','A060','A061','A062']),allocated=4,rows=[scores[c] for c in ['A059','A060','A061','A062'] if c in scores],new_branch_arrivals=sum(d['actual_new_command'] for d in details),candidate_runs=len(details),details=details,pairs=pairs,interpretation='new preparation decision never reached and no candidate-attributable command fork; inherited motion, joint failures and layout-only differences cannot establish benefit or harm of that untriggered decision')
 write(SP/'S011_completed_review.json',out)
 print('S009',assessment);print('S011',dict(arrivals=out['new_branch_arrivals'],candidates=out['candidate_runs'],pairs=pairs));print('STATUS',status())
if __name__=='__main__':main()
