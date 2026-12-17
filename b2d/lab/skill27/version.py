"""Independent infrastructure sealing; never edits a parent lock."""
from b2d.lab.core import *
def seal(version):
 path=PROJECT/'configs/research/skill27/tools.lock.json'
 parent=sha(path) if path.exists() else sha(PROJECT/'configs/research/domain27/tools.lock.json')
 if path.exists():
  dest=study_path('skill27')/'tool_versions'/(parent+'.json')
  if not dest.exists():write(dest,read(path))
 files=[p for base in ['b2d/lab/skill27','configs/research/skill27','tests/research/skill27','docs/research/skill27'] for p in (PROJECT/base).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='tools.lock.json']
 write(path,{'version':version,'parent':parent,'files':{str(p.relative_to(PROJECT)):sha(p) for p in files}})
 return parent
if __name__=='__main__':
 import sys
 seal(sys.argv[1])
