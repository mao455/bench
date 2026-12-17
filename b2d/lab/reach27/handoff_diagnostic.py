"""Offline-only raw object/robot audit of a completed handoff; no policy imports."""
import sys,json
import numpy as np,h5py,yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT
from .state import SP,LAB,read,write,lines
from .geometry import events

def centers(poses,offset):
    poses=np.asarray(poses);return poses[:,:3]+Rotation.from_quat(poses[:,3:]).apply(np.broadcast_to(offset,(len(poses),3)))

def diagnose(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];out=[]
    cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());zones=[next(v for v in stage['success_condition']['conditions'] if v['type']=='object_in_container_zone') for stage in cfg['metrics']['stages']];offsets={z['object']:z['object_center_offset'] for z in zones};box_offset=zones[0]['container_center_offset']
    for ep in card['episodes']:
        ev=events(run,ep);handoff=next((e['tick'] for e in ev if e['skill_event'] in ('prepare_ACT_handoff','handoff_to_ACT')),None)
        arrived=next((e['tick'] for e in ev if e['skill_event']=='bridge_measured_arrival'),None)
        prospective=next((e for e in ev if e['skill_event']=='bridge_prospective_condition'),None)
        row=dict(card=cid,run=run.name,episode=ep,handoff_tick=handoff,bridge_arrival_tick=arrived,prospective_condition=prospective,scope='offline truth; official scoring-center offsets rotated by recorded xyzw; never passed to candidate',coordinate_reference='world geometric/scoring centers, not asset root origins')
        with h5py.File(next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:
            box=centers(f['objects/obj_212_basket_1/pose_world'][:],box_offset);origin=min(400,len(box)-1) if handoff is None else handoff
            shift=np.linalg.norm(box-box[origin],axis=1)*1000;window=shift[origin:min(len(shift),origin+151)]
            row.update(box_shift_early150_max_mm=float(max(window)),box_shift_early150_over20=bool(max(window)>20),box_shift_full_max_mm=float(max(shift[origin:])),box_shift_first_over20_tick=next((t for t in range(origin,len(shift)) if shift[t]>20),None),box_shift_final_mm=float(shift[-1]))
            balls={}
            for name in ('obj_058_golf_ball_4','obj_053_mini_soccer_ball_2','obj_056_tennis_ball_3'):
                pos=centers(f['objects/'+name+'/pose_world'][:],offsets[name]);dz=pos[:,2]-pos[0,2]
                balls[name]=dict(first_lift30mm=next((t for t in range(origin,len(pos)) if dz[t]>.03),None),max_lift_mm=float(max(dz[origin:])*1000),final_xy_box_mm=float(np.linalg.norm(pos[-1,:2]-box[-1,:2])*1000))
            q=f['robot/qpos'][:];cmd=f['action/commanded'][:]
            row.update(balls=balls,max_measured_joint_step_rad=float(np.max(abs(np.diff(q[origin:],axis=0)))),max_tracking_command_at_same_frame_rad=float(np.max(abs(q[origin:]-cmd[origin:]))))
        result=next((r for r in lines(SP/'results.jsonl') if r['card_id']==cid),None)
        if result:row['delivery']=next(r for r in result['rows'] if r['episode']==ep)
        row['judgment']=('not_reached' if handoff is None else 'box_motion_counterexample' if row['box_shift_early150_over20'] else 'early_box_motion_hypothesis_retained')
        out.append(row)
    write(SP/f'{cid}_handoff_diagnostic.json',out);return out
if __name__=='__main__':print(json.dumps(diagnose(sys.argv[1]),ensure_ascii=False))
