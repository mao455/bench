"""Independent causal replay of current masked stereo and original box-belief gates."""
import copy,hashlib,io,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .late_box import LateBox
from .identity_cutoff import equivalent


def replay(rows,root,layout,directory,source,archived=False):
 sys.path.insert(0,str(directory));from robot import Robot
 from routes import Routes
 from collision_geometry import hand_bounds
 urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);p=SimpleNamespace(robot=robot,routes=Routes(robot,urdf),hand_bounds=hand_bounds(urdf),layout=layout,event=lambda *a,**k:None);tracker=LateBox();bad=[];images=0
 if rows:tracker.history=[r for r in rows[0]['legacy_history'] if r['tick']<rows[0]['input_cutoff_tick']]
 with h5py.File(source) as f:
  for seq,e in enumerate(rows):
   t=e['input_cutoff_tick'];rgb={}
   if t<400 or e['sequence']!=seq:bad.append([t,'time_or_sequence'])
   if e['names']!=list(layout.names) or not np.array_equal(e['q_measured'],f['robot/qpos'][t]) or not np.array_equal(e['previous_target'],f['action/commanded'][t-1]):bad.append([t,'actual_named_inputs'])
   for name,d in e['raw_RGB'].items():
    im=np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{name}/rgb'][t],np.uint8).tobytes())).convert('RGB')) if archived else np.asarray(Image.open(root/'audit'/d['artifact']).convert('RGB'))
    if hashlib.sha256(im.tobytes()).hexdigest()!=d['sha256']:bad.append([t,'current_RGB_hash'])
    rgb[name]=im;images+=1
   for k,v in e['state'].items():setattr(p,k,copy.deepcopy(v))
   p.t=t+1;p.last_target=np.asarray(e['previous_target'],np.float32);obs=Obs(q=np.asarray(e['q_measured']),rgb=rgb,instruction='');before=LateBox();before.belief=copy.deepcopy(tracker.belief);before.history=copy.deepcopy(tracker.history);before.active=tracker.active;before.last_update=tracker.last_update;before.sequence=tracker.sequence;result=tracker.update(p,obs,e['legacy_proposal'],e['ball_observation'],e['enabled'])
   expected={k:v for k,v in e.items() if k not in ['raw_RGB','state']};actual={k:v for k,v in result.items() if k not in ['raw_RGB','state']}
   if not equivalent(actual,expected):bad.append([t,'current_model_and_history_replay'])
   mutant=SimpleNamespace(q=obs.q.copy(),rgb=dict(rgb,future_frame=np.ones((1,1,3),np.uint8)),future_native=[999]*3,future_score=True);again=before.update(p,mutant,e['legacy_proposal'],e['ball_observation'],e['enabled'])
   if not equivalent(result,again):bad.append([t,'future_dependence'])
   if result['model_observed_tick'] is not None and result['model_observed_tick']>t:bad.append([t,'future_source_time'])
 return dict(status='failed' if bad else 'verified' if rows else 'not_reached',predictions=len(rows),current_source_images=images,failures=bad,scope='Exact new MaskedBox and BoxBelief replay from current RGB/q, original logged current overhead outputs and causal history arithmetic; future fields cannot change result. Original overhead tracker itself is an unchanged logged input, not newly certified. Archived proof uses decoded JPEG; physical audit uses exact lossless current stereo.')


def audit(cid):
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));rows=[e for e in events(root,c['episodes'][0]) if e['skill_event']=='choice27_late_box_prediction'];source=next((root/'recordings').rglob('*.hdf5'));out=replay(rows,root,layout,CANDIDATES/c['option'],source);write(SP/f'{cid}_late_box_cutoff.json',out);return out

if __name__=='__main__':
 if sys.argv[1]=='proof':
  name=sys.argv[2];c=read(SP/'cards/C113.json');root=LAB/'runs'/c['run_id'];r=read(SP/f'{name}_C113_late_box_proof.json');rows=[e for e in r['events'] if e['skill_event']=='choice27_late_box_prediction'];out=replay(rows,root,JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json')),CANDIDATES/name,next((root/'recordings').rglob('*.hdf5')),True);write(SP/f'{name}_late_box_raw_proof.json',out);print(out)
 else:print(audit(sys.argv[1]))
