"""Current wrist depth before closure, joined to truth only after prediction.

No ACT calls or simulator execution. Missing/raw-versus-JPEG inputs are explicit.
"""
import sys,io,hashlib
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.control import Obs
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1';sys.path.insert(0,str(root))
    from robot import Robot
    from held_sphere import observe
    robot=Robot(URDF);geometry=Geometry();prior=read(root/'wrist_nominal_prior_v2.json');cams=['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right'];rows=[]
    for cid in ['G035','G038','G039']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);entry=next(e for e in ev if e.get('selected_route'));route=entry['selected_route'];C=np.array(route['center']);controls=[e for e in ev if e['skill_event']=='mesh27_control'];start=next(e['tick'] for e in controls if e['stage']=='approach');end=next((e['tick'] for e in controls if e['stage']=='close'),controls[-1]['tick']);ticks=sorted(set([start-1,start,end-12,end-8,end-4,end-1,end]));layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];audit=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            for tick in ticks:
                e=layers[tick];saved=run/'audit/observations'/f'{c["episodes"][0]}_{tick+1}.npz';exact=saved.exists()
                if exact:
                    data=np.load(saved);rgb={cam:data[cam] for cam in cams}
                else:rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][max(0,tick-1)],np.uint8).tobytes())).convert('RGB')) for cam in cams}
                matched=all(hashlib.sha256(rgb[cam].tobytes()).hexdigest()==e.get('rgb_sha256',{}).get(cam) for cam in cams)
                obs=Obs(q=np.array(e['q']),rgb=rgb,instruction='');predictions,report=observe(obs,robot,geometry,names,prior,C,route['table_z_m'])
                # Privileged labels are unavailable to observe(), and never select a detection.
                actual=audit['C'][tick,1];row=dict(card=cid,tick=tick,relative_to_approach=tick-start,relative_to_close_or_abort=tick-end,raw_RGB_match=matched,predictions=predictions,reason=report['reason'],reference_error_m=float(np.linalg.norm(C-actual)),prediction_errors_m=[float(np.linalg.norm(np.array(v['center'])-actual)) for v in predictions],scope='wrist geometric hypothesis, not possession/contact; original input equality recorded separately')
                rows.append(row);print(cid,tick,'raw',matched,'count',len(predictions),'old_mm',round(row['reference_error_m']*1000,2),'new_mm',[round(x*1000,2) for x in row['prediction_errors_m']],flush=True)
    write(SP/'capture_refresh_probe.json',dict(rows=rows,simulation_calls=0,ACT_calls=0,scope='actual observer on historical legal inputs; offline truth appended only for audit; not a dynamics counterfactual'))

if __name__=='__main__':main()
