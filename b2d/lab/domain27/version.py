"""Independent infrastructure sealing; never edits a parent lock."""
from b2d.lab.core import *
def seal(version):
 path=PROJECT/'configs/research/domain27/tools.lock.json'
 parent=sha(path) if path.exists() else sha(PROJECT/'configs/research/solve27/tools.lock.json')
 if path.exists():
  dest=study_path('domain27')/'tool_versions'/(parent+'.json')
  if not dest.exists():write(dest,read(path))
 files=[p for base in ['b2d/lab/domain27','configs/research/domain27','tests/research/domain27','docs/research/domain27'] for p in (PROJECT/base).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='tools.lock.json']
 write(path,{'version':version,'parent':parent,'files':{str(p.relative_to(PROJECT)):sha(p) for p in files}})
 return parent
if __name__=='__main__':
 import sys
 seal(sys.argv[1])
