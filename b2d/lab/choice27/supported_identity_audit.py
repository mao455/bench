"""Offline only: compare recorded supported-sphere hypotheses with native centers."""
import sys
import h5py
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP


def audit(cid):
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
 rows=[];R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);path=next((run/'recordings').rglob('*.hdf5'))
 with h5py.File(path) as f:
  for e in ev:
   if e['skill_event']!='choice27_supported_prediction' or e['observation'] is None:continue
   tick=e['input_cutoff_tick'];d=e['observation'];observed=d['observed_tick'];C=np.array(d['center'])
   truth=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-T)
   oldtruth=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][observed],[-.0065395,-.0304375,.0209435])-T)
   rows.append(dict(tick=tick,observed_tick=observed,age_ticks=tick-observed,reason=e['reason'],eligible=e['eligible'],hypothesis_m=C.tolist(),native_current_center_m=truth.tolist(),current_center_error_mm=float(np.linalg.norm(C-truth)*1000),observation_time_error_mm=float(np.linalg.norm(C-oldtruth)*1000),native_motion_since_observation_mm=float(np.linalg.norm(truth-oldtruth)*1000)))
 vals=[r['current_center_error_mm'] for r in rows];out=dict(card=cid,rows=rows,selected_frames=len(rows),median_error_mm=float(np.median(vals)) if vals else None,source_sha256=sha(run/'policy.log'),scope='Native poses used only in isolated offline audit after recorded legal predictions. xyzw quaternion follows official center-offset utility. Consecutive frames are not independent experiments; no truth is returned to policy.')
 write(SP/f'{cid}_supported_identity_audit.json',out)
 print(cid,'selected',len(rows),'median error',out['median_error_mm'])
 for row in rows:
  if row['tick'] in [400,447,450]:print(row)
 return out


if __name__=='__main__':
 for cid in sys.argv[1:]:audit(cid)
