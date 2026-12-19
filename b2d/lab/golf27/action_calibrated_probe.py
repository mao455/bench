"""Evaluate a new ACT-conditioned observation domain using already logged chunks."""
import sys,io,json
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import URDF
from .state import SP

def main():
    parent=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1';sys.path.insert(0,str(parent));sys.path.insert(0,str(root))
    from robot import Robot
    from action_goal_prior import propose
    from stereo_cap_cached import Observer
    from calibration_memory import CalibrationMemory
    from b2d.lab.reach27.geometry import Geometry
    geometry=Geometry();robot=Robot(URDF);prior=read(parent/'capture_prior.json');calibration=read(parent/'calibration.json');rows=[]
    spec=SP/'evidence/action_calibrated_spec.json';value=dict(cards=[f'G{i:03d}' for i in range(1,29)],eligible_query_offsets=[0,10,20,30,40],eligible='actual ACT query after existing bridge_done; independent of failure labels',source_sha256=sha(root/'action_goal_prior.py'),observer_sha256=sha(root/'stereo_cap_cached.py'),memory_sha256=sha(root/'calibration_memory.py'),prediction='a consistent initial camera calibration remains valid under the fixed-camera protocol; current stereo observations and current ACT XY proposal establish target candidates; competing prediction: calibration or object ambiguity remains',scope='all28 development trajectories; JPEG current images, exact logged current-query action chunks; no additional ACT inference or simulation')
    if spec.exists() and read(spec)!=value:raise ValueError('Action-goal probe spec drift')
    if not spec.exists():write(spec,value)
    for cid in value['cards']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));all_events=lines(run/'audit/attempt27_layers.jsonl');events=[e for e in all_events if e.get('ACT_network_output') and e['legal_controller_state_before_observe'].get('bridge_done')];memory=CalibrationMemory();observer=Observer();cursor=0;src=next((run/'recordings').rglob('*.hdf5'));labels=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')
        with h5py.File(src) as f:
            for offset in value['eligible_query_offsets']:
                if offset>=len(events):rows.append(dict(card=cid,query_offset=offset,status='not_reached'));continue
                e=events[offset];t=e['tick'];path=run/e['ACT_network_output']['file'];chunk=np.load(path);anchor,report=propose(robot,layout,chunk['denormalized'],chunk['model_joint_names'].tolist(),prior['held_center_local_m']);frame=max(0,t-1)
                rgb={k:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{k}/rgb'][frame],np.uint8).tobytes())).convert('RGB')) for k in ['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']};obs=Obs(q=np.array(e['q']),rgb=rgb,instruction='')
                while cursor<len(all_events) and all_events[cursor]['tick']<=t:
                    item=all_events[cursor];memory.update(item['legal_controller_state_before_observe'].get('support_source',{}),item['tick']);cursor+=1
                candidates,observation_report=observer.observe(obs,geometry,layout.names,t,memory.calibration,anchor)
                detection=candidates[0] if len(candidates)==1 else None
                truth=labels['C'][frame,1];error=None if detection is None else float(np.linalg.norm(detection['center']-truth));row=dict(card=cid,tick=t,query_offset=offset,status='observed' if detection is not None else 'unknown',goal_prior=report,observation_report=observation_report,candidates=candidates,detection=detection,offline_anchor_error_m=None if anchor is None else float(np.linalg.norm(anchor-truth)),offline_error_m=error,chunk_sha256=sha(path),extra_ACT_calls=0,source_frame=frame);rows.append(row)
                print(cid,t,offset,'anchor_mm',None if anchor is None else round(row['offline_anchor_error_m']*1000,1),'observer_mm',None if error is None else round(error*1000,1),flush=True)
    def plain(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    observed=[r for r in rows if r['status']=='observed'];result=dict(rows=rows,spec_sha256=sha(spec),observed_rows=len(observed),observed_cards=len({r['card'] for r in observed}),over18mm=sum(r['offline_error_m']>.018 for r in observed),extra_ACT_calls=0,simulation_calls=0)
    write(SP/'action_calibrated_probe.json',json.loads(json.dumps(result,default=plain)));print({k:v for k,v in result.items() if k!='rows'})

if __name__=='__main__':main()
