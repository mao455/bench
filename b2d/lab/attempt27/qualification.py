"""Explicit prefix qualification never clears an unresolved whole-run failure."""
from b2d.lab.core import read,lines,LabError,sha
from .state import SP,candidate_hash

def first400_gate(cards,scores,expected_hash):
 reasons=[]
 if len(cards)!=5 or len({c['episodes'][0] for c in cards})!=5:reasons.append('five distinct source layouts required')
 if any(c.get('candidate_hash')!=expected_hash for c in cards):reasons.append('mixed or changed source code')
 if any(c['id'] not in scores for c in cards):reasons.append('source outcome missing')
 rows=[scores[c['id']] for c in cards if c['id'] in scores];passes=sum(r.get('Q1')=='pass' and r.get('M')=='pass' for r in rows)
 if passes<4:reasons.append('Q1 and M gate not met')
 if any(r.get('J400')!='pass' for r in rows):reasons.append('prefix joint conformance unresolved')
 return dict(allowed=not reasons,reasons=reasons,source_n=len(cards),Q1_M_pass=passes,full_run_qualification=False,suffix_joint_failures_preserved=sum(r.get('Jfull')=='fail' for r in rows))

def first400_assessment(spec,option):
 q=spec.get('qualification')
 if not q:return False
 if q.get('scope')!='first400_only' or q.get('method')!=option['name'] or option.get('role')!='assessment':raise LabError('Invalid qualification scope or method role')
 if len(spec.get('order',[]))!=20 or q.get('blocks')!=[10,10] or q.get('required_per_block')!=8:raise LabError('Original20-layout qualification design required')
 cards=[read(SP/'cards'/f'{cid}.json') for cid in q.get('source_cards',[])];scores={r['card_id']:r for r in lines(SP/'results.jsonl')};gate=first400_gate(cards,scores,q['candidate_hash'])
 if any(c['option']!=option['name'] for c in cards):raise LabError('Qualification source method mismatch')
 if not gate['allowed']:raise LabError('First400 assessment rejected: '+str(gate['reasons']))
 if q.get('source_gate_sha256')!=sha(SP/'S007_first_admission_result.json'):raise LabError('Qualification gate receipt drift')
 return True
