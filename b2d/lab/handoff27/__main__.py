"""Read-only status and explicitly offline steps; simulation has no authorization."""
import sys,json,importlib
from .state import budget,require_simulation_budget
from .audit import SP
from b2d.lab.core import read
if len(sys.argv)<2 or sys.argv[1]=='status':print(json.dumps(dict(budget=budget(),summary=read(SP/'audit_summary.json') if (SP/'audit_summary.json').exists() else None),ensure_ascii=False,indent=2))
elif sys.argv[1] in ['run','reserve','train']:require_simulation_budget()
elif sys.argv[1] in ['audit','recompute','aa_audit','geometry_screen','shape_replay','propose','artifacts','publish']:importlib.import_module('b2d.lab.handoff27.'+sys.argv[1]).main()
else:raise SystemExit('Unsupported command')
