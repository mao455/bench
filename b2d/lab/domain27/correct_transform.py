from b2d.lab.core import *
import h5py,numpy as np,cv2,sys,yaml
sp=study_path('domain27');R=np.array([[0.,-1,0],[1,0,0],[0,0,1.]])
sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import state_utils as su
cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());z=next(v for v in cfg['metrics']['stages'][0]['success_condition']['conditions'] if v['type']=='object_in_container_zone')
for p in (sp/'history').glob('*/features.json'):
 data=read(p)
 if 'transform_correction' in data:continue
 write(p.with_name('features_v0_translation_omitted.json'),data)
 role=p.parent.name.split('_')[1];ep=int(p.parent.name.split('_')[0]);pair=next(v for v in read(sp/'history_pairs.json')['development'] if v['episode']==ep);run=LAB/'runs'/pair['old_run' if role=='P0' else 'new_run'];rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
 with h5py.File(rec) as f:truth=np.array([su.quat_rotate_vector(v,z['object_center_offset']) for v in f['objects/'+z['object']+'/pose_world'][:]])
 data['geometry_error_m']=[float(np.linalg.norm(R@np.array(v['center'])+np.array([.5,-.43,.75])-truth[v['tick']])) for v in data['features'] if v['center'] is not None]
 data['transform_correction']={'R':R.tolist(),'translation_m':[.5,-.43,.75],'source':'nominal spawner and resolve_table_heights; not runtime extrinsics','reason':'v0 omitted translation; absolute errors invalid; relative masking unaffected'}
 write(p,data);print(p.parent.name,'corrected median',np.median(data['geometry_error_m']))
run=LAB/'runs/20261217_141501_c61332bf';rec=next((run/'recordings').rglob('*.hdf5'))
with h5py.File(rec) as f:
 imgs=[]
 for t in (20,40,50,65,85):
  im=cv2.hconcat([cv2.resize(cv2.imdecode(f['cameras/'+cam+'/rgb'][t],1),(320,240)) for cam in ('cam_overhead','cam_wrist_left','cam_wrist_right')]);cv2.putText(im,str(t),(5,20),0,.6,(255,255,255),1);imgs.append(im)
 cv2.imwrite(str(sp/'1620_observation.jpg'),cv2.vconcat(imgs))
