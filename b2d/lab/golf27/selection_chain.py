"""Multi-batch history can override a locally discriminating but unreachable trial."""
from b2d.lab.core import read
from b2d.lab.handoff27.research_loop import decide
from .state import SP

def decision(entry,mechanism):
 history=[read(p) for p in sorted((SP/'auto_history').glob('*.json'))];relevant=[r['entry'] for r in history if r['mechanism']==mechanism and r['entry']['batch']!=entry['batch']];return decide(relevant+[entry])

def next_action(history_decision,discrimination):
 action=history_decision.get('research_action')
 if action=='backtrack_entry':return 'repair_upstream_entry_before_retrial'
 if action=='backtrack_mechanism':return 'rebuild_common_mechanism'
 if action=='validate_successor_gain':return 'independent_validation'
 return discrimination.get('next_method','rebuild_discriminating_experiment')
