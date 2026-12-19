"""Shared-input prefix replay of the real first-ball controller and source gate.

Recorded JPEG frames are not the original raw policy RGB. Their hashes and the
parent reconstruction error are reported; this is never candidate dynamics.
"""
import sys,os,io,hashlib
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import *
from b2d.control import JointLayout,Obs
from .state import SP

def replay(cid):
 path=PROJECT/'research/work/golf27/B/rep1/precontact_source_v1';sys.path.insert(0,str(path));os.chdir(PROJECT/'data/Bench2Dex')
 from first_ball import Policy
 from source_parent import SupportSource as OriginalSource
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];spec=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');layout=JointLayout.from_dict(spec);parent=Policy(layout);child=Policy(layout);parent.support_source=OriginalSource();pe=[];ce=[];parent.event=lambda name,**kw:pe.append(dict(event=name,tick=parent.t-1,**kw));child.event=lambda name,**kw:ce.append(dict(event=name,tick=child.t-1,**kw));logs=lines(run/'audit/attempt27_layers.jsonl');rows=[];first=None
 cams=['cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right']
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  for t,e in enumerate(logs[:180]):
   saved=run/'audit/observations'/f'{c["episodes"][0]}_{t+1}.npz';exact=saved.exists()
   if exact:
    data=np.load(saved);rgb={cam:data[cam] for cam in cams}
   else:rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][max(0,t-1)],np.uint8).tobytes())).convert('RGB')) for cam in cams}
   matched=all(hashlib.sha256(rgb[cam].tobytes()).hexdigest()==e['rgb_sha256'][cam] for cam in cams);obs=Obs(q=np.array(e['q'],np.float32),rgb=rgb,instruction='');before=len(ce);parent.observe(obs);child.observe(obs);a=parent.act(obs);b=child.act(obs);parent.last_target=a[0].copy();child.last_target=b[0].copy();delta=float(np.max(abs(a-b)));error=float(np.max(abs(a[0]-e['issued'])));gate=[v for v in ce[before:] if v['event']=='golf27_source_gate'];rows.append(dict(tick=t,original_RGB_hashes_match=matched,parent_reconstruction_error_rad=error,command_difference_rad=delta,source_gate=gate))
   if delta>1e-5:
    first=dict(tick=t,difference_rad=delta,changed_joints=[layout.names[i] for i in np.flatnonzero(abs(a[0]-b[0])>1e-5)],parent_mode=parent.mode,child_mode=child.mode,parent_center=None if parent.C is None else parent.C.tolist(),child_center=None if child.C is None else child.C.tolist());break
 out=dict(card=cid,first_command=first,checks=rows,first_source_change=next((r['tick'] for r in rows if any(g.get('changed') for g in r['source_gate'])),None),maximum_parent_reconstruction_error_rad=max(r['parent_reconstruction_error_rad'] for r in rows),all_raw_RGB_match=all(r['original_RGB_hashes_match'] for r in rows),same_input_to_both_controllers=True,ACT_calls=0,simulation_calls=0,scope='actual production first-ball/source functions; common historical q and available raw/JPEG RGB; first issued fork only; reconstructed pixels are explicitly marked')
 write(SP/'replays'/f'{cid}_precontact_source.json',out);print({k:v for k,v in out.items() if k!='checks'},flush=True)
 return out
if __name__=='__main__':replay(sys.argv[1])
