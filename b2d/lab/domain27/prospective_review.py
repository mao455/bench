"""Compare locked forecasts with outcomes; abstentions remain coverage failures."""
from b2d.lab.core import *
SP=study_path('domain27')
def build():
 c=read(SP/'comparison.json');cards=lines(SP/'experiment_cards.jsonl');results=lines(SP/'results.jsonl');out=[]
 selection=read(SP/'screen_selection.json') if (SP/'screen_selection.json').exists() else None
 b=0.;delta=.02
 for p in c['pairs']:
  if p['A']!='associated_A' or p['B'] not in ('associated_B','verification_B'):continue
  br=p['branch'];x=br['x_m'] if br else None;pred='unknown' if x is None or abs(x-b)<=delta else 'B' if x<b-delta else 'A'
  actual=p['G360_outcome'];direction='B' if actual=='B_only' else 'A' if actual=='A_only' else 'tie'
  out.append({'pair':[p['run_A'],p['run_B']],'episode':p['episode'],'split':p['split'],'x_m':x,'b_m':b,'delta_m':delta,'prediction':pred,'actual_G_direction':direction,'directional_correct':None if pred=='unknown' else pred==direction,'causal_eligible':p['prefix']['compatible'] and p['independent_intervention_steps']>0,'rule_time':selection.get('time') if selection else None,'note':'rule must precede paired runs; early1621 used b=0 and retained separately, not retrospectively rescored'})
  if p['episode']==1621:
   out[-1].update(b_m=0.,prediction=br['prediction'] if br else 'unknown',directional_correct=False if br and direction=='tie' else None,rule_time='original card/branch log')
 n=len(out);covered=[r for r in out if r['prediction']!='unknown']
 r={'rows':out,'layout_n':n,'prediction_coverage':len(covered)/n if n else None,'directional_correct_count':sum(r['directional_correct'] is True for r in covered),'covered_n':len(covered),'ties':'neither method wins; directional predictions not credited','warning':'no per-history probability estimates; small-layout uncertainty only'}
 write(SP/'prediction_review.json',r);return r
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
