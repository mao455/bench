"""Offline correction: stationary boxed balls are not controlled transport."""
import sys
import numpy as np
from b2d.lab.core import *
def controlled_windows(ball,palm,window=10):
 ball=np.asarray(ball);palm=np.asarray(palm);z=ball[:,2]-ball[0,2];result=[]
 for t in range(len(ball)-window+1):
  end=t+window-1;db=ball[end]-ball[t];dp=palm[end]-palm[t];bn=np.linalg.norm(db);pn=np.linalg.norm(dp);rel=ball[t:end+1]-palm[t:end+1];spread=np.max(np.linalg.norm(rel-rel.mean(0),axis=1))
  # Both must move: the earlier proximity-only proxy could accept a static
  # already boxed ball while the nearby palm moved slowly.
  if np.all(z[t:end+1]>.02) and bn>.01 and pn>.01 and np.dot(db,dp)/(bn*pn)>.8 and spread<.015:result.append(t)
 return result

def audit(path):
 p=Path(path);a=np.load(p/'trajectories.npz');rows=[]
 for i,ball in enumerate(a['balls']):
  windows=controlled_windows(ball,a['palm'][:,1]);rows.append({'ball':i,'first':windows[0] if windows else None,'windows':windows})
 result={'version':'motion-proxy-v2','source_sha256':sha(p/'trajectories.npz'),'definition':'10 elevated samples; ball AND right palm move >10mm; displacement cosine>.8; relative spread<15mm','contact_confirmed':False,'prior_proxy_preserved':'diagnostic.json transport_proxy, v1; do not silently rewrite preregistered endpoints','events':rows}
 write(p/'motion_audit_v2.json',result);return result
if __name__=='__main__':
 for p in (study_path('solve27')/'diagnostics').glob('*'):
  if (p/'trajectories.npz').exists():
   r=audit(p);print(p.name,[x['first'] for x in r['events']])
