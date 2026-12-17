"""Read-only historical development audit; legal vision features precede truth labels."""
from pathlib import Path
import sys,json,hashlib,importlib.util
import numpy as np,h5py,cv2,yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import *
from b2d.control import Obs,JointLayout
from b2d.policies.custom import Policy as Hold
SP=study_path('domain27')
def estimator(candidate):
 sys.path.insert(0,str(candidate));spec=importlib.util.spec_from_file_location('offline_base',candidate/'base.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 p=m.Policy.__new__(m.Policy);p.native=None;Hold.__init__(p)
 from robot import Robot
 p.robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/configs/collect/default.yaml').read_text());p.calibration={}
 for side,link in [('left','L_arm_wrist_3_link'),('right','wrist_3_link')]:
  c=next(v for v in cfg['camera_list'] if v['id']=='cam_wrist_'+side);v=cfg['robot_wrist_camera_profiles']['multi_ur5_wuji_with_flange']['cam_wrist_'+side];M=np.eye(4);M[:3,:3]=Rotation.from_euler('xyz',v['offset_rpy']).as_matrix();M[:3,3]=v['offset_xyz'];p.calibration[side]=(link,M,np.array(c['fisheye_camera_matrix']),np.array(c['fisheye_distortion_coefficients']))
 return p

def main():
 p=estimator(PROJECT/'research/work/domain27/B/rep1/enclosure_A');c=read(study_path('solve27')/'comparison.json')
 pairs=[v for v in c['pairs'] if v['candidate']=='rgb_enclosure_v2' and v['full_task_comparison'] and v['split']!='validation']
 group={};rows=[]
 for v in pairs:
  m=read(LAB/'runs'/v['new_run']/'manifest.json');sm=read(Path(m['snapshot'])/'snapshot.json');pol=Path(m['candidate'])
  if pol.is_absolute():pol=pol.relative_to(PROJECT)
  h=digest({str(x.relative_to(Path(m['snapshot'])/pol)):sha(x) for x in (Path(m['snapshot'])/pol).glob('*') if x.is_file()})
  group.setdefault(h,[]).append(v['episode']);v['candidate_content_hash']=h
 write(SP/'history_pairs.json',{'source':str(study_path('solve27')/'comparison.json'),'development':pairs,'by_candidate_content':group,'historical_validation_summary_only':c['scoped_summary']['validation'],'warning':'different global snapshots need candidate-content verification; old validation not used for feature selection'})
 # Representative old development: both-success, P0-only, stage-discordant both-failure.
 for ep in (1307,1619,1609,1618):
  pair=next(v for v in pairs if v['episode']==ep)
  for role,rid in [('P0',pair['old_run']),('A',pair['new_run'])]:
   run=LAB/'runs'/rid;rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));layout=read(run/f'audit/layout_episode_{ep:06d}.json');p.layout=JointLayout.from_dict(layout);p.reset();names=p.layout.names
   with h5py.File(rec) as f:
    n=min(220,len(f['robot/qpos']));features=[];imgs=[]
    for t in range(n):
     q=f['robot/qpos'][t];qd=dict(zip(names,q));P=p.robot.pose(qd)
     rgb={cam:cv2.cvtColor(cv2.imdecode(f['cameras/'+cam+'/rgb'][t],1),cv2.COLOR_BGR2RGB) for cam in ('cam_wrist_left','cam_wrist_right')}
     p.t=t+1;d=p.locate(Obs(q,rgb,''),qd)
     cmd=f['action/commanded'][t];ids=[names.index('right_finger'+str(i)+'_joint1') for i in (2,3)]
     features.append({'tick':t,'center':None if d is None else d[0].tolist(),'radius':None if d is None else d[1],'u':None if d is None else d[4],'palm':P.tolist(),'tracking_error_rad':float(np.max(np.abs(cmd[ids]-q[ids]))),'tip_min_z':min(p.robot.pose(qd,f'right_finger{i}_tip_link')[2,3] for i in (1,2,3))})
     if t in (40,55,70,85,110,145,160):
      im=cv2.hconcat([cv2.resize(cv2.imdecode(f['cameras/'+cam+'/rgb'][t],1),(320,240)) for cam in ('cam_overhead','cam_wrist_left','cam_wrist_right')]);cv2.putText(im,f'{role} ep{ep} tick{t}',(5,20),0,.55,(255,255,255),1);imgs.append(im)
    out=SP/'history'/f'{ep}_{role}';out.mkdir(parents=True,exist_ok=True);cv2.imwrite(str(out/'frames.jpg'),cv2.vconcat(imgs))
    # Features were extracted without truth. Mask exactly 8 steps in visible spans.
    hides=[]
    for t in range(n-8):
     a,b=features[t],features[t+8]
     if a['center'] is None or b['center'] is None:continue
     C=np.array(a['center']);Z=np.array(b['center']);Ta=np.array(a['palm']);Tb=np.array(b['palm']);rigid=Tb[:3,:3]@Ta[:3,:3].T@(C-Ta[:3,3])+Tb[:3,3]
     x=None
     if t>=4 and features[t-4]['center'] is not None:
      ca=np.array(features[t-4]['center']);tp=np.array(features[t-4]['palm']);world=float(np.linalg.norm(C-ca));hand=float(np.linalg.norm(Ta[:3,:3].T@(C-Ta[:3,3])-tp[:3,:3].T@(ca-tp[:3,3])));x=world-hand
     hides.append({'tick':t,'x_world_minus_hand_motion_m':x,'world_error_m':float(np.linalg.norm(C-Z)),'hand_error_m':float(np.linalg.norm(rigid-Z)),'observed_gap':8,'source':'JPEG legal RGB reappearance, not exact ACT replay'})
    # Truth only read after all image features, for independent error labels.
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import state_utils as su
    cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());z=next(v for v in cfg['metrics']['stages'][0]['success_condition']['conditions'] if v['type']=='object_in_container_zone');truth=np.array([su.quat_rotate_vector(v,z['object_center_offset']) for v in f['objects/'+z['object']+'/pose_world'][:n]])
    R=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    err=[float(np.linalg.norm(R@np.array(v['center'])+np.array([.5,-.43,.75])-truth[v['tick']])) for v in features if v['center'] is not None]
    # Rigid-base R has no translation in existing audit; verify against runtime transform separately.
    write(out/'features.json',{'features':features,'hidden_reappearance':hides,'truth_source':'post-run HDF5 xyzw and locked object center offset, researcher only','geometry_error_m':err,'full_base_transform_validation':'Rz90 plus [0.5,-0.43,0.75]m; frozen spawner and table support, complete transform','raw_ACT_available':role=='P0','candidate_raw_ACT':'unknown historical logging; never reconstructed from JPEG'})
    row={'episode':ep,'role':role,'run':rid,'n':n,'visible':sum(v['center'] is not None for v in features),'geometry_error_median_m':float(np.median(err)) if err else None,'hide_count':len(hides),'hide_world_median_m':float(np.median([v['world_error_m'] for v in hides])) if hides else None,'hide_hand_median_m':float(np.median([v['hand_error_m'] for v in hides])) if hides else None,'first_tracking_over_.5':next((v['tick'] for v in features if v['tracking_error_rad']>.5),None),'run_source_hash':read(run/'manifest.json')['source_hash']};rows.append(row);print(json.dumps(row),flush=True)
 write(SP/'history_audit.json',{'rows':rows,'unit':'independent layouts; overlapping masked frames are not samples','limits':'only representative development; no exact ACT reconstruction; no online evidence from masking'})
if __name__=='__main__':main()
