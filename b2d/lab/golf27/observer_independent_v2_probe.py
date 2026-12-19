"""Whole historical allocation coverage, with explicit raw/JPEG input provenance."""
import sys,io,json,time
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.control import Obs
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
    parent=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1'
    sys.path.insert(0,str(parent));sys.path.insert(0,str(root));from raised_identity_v4 import Observer
    cards=[read(SP/'cards'/f'G{i:03d}.json') for i in range(25,29)];ticks=[0,19,39,79,159,239,319,399]
    spec=dict(cards=[c['id'] for c in cards],input_ticks=ticks,source_files={p.name:sha(p) for p in root.glob('*.py')},
              criterion='unique supported cross-view hypothesis with physical camera, uncertainty separation and surrounding support; forecast: admitted localization error at most18mm, coverage remains measured/unknown',
              audit_bands_m=[.010,.018,.050],scope='same four predeclared validation layouts; corrected same-input-tick loader, unchanged frozen observer; repeated observations are not independent trials; observation-only validation, no control benefit',simulation_calls=0,training=0)
    path=SP/'evidence/observer_independent_v2_spec.json'
    if path.exists() and read(path)!=spec:raise ValueError('Coverage spec drift')
    if not path.exists():write(path,spec)
    geometry=Geometry();rows=[]
    for c in cards:
        run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];src=next((run/'recordings').rglob('*.hdf5'));labels=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')
        with h5py.File(src) as f:
            for tick in ticks:
                if tick>=len(f['robot/qpos']):continue
                raw=run/'audit/observations'/f'{c["episodes"][0]}_{tick+1}.npz';frame=tick
                if raw.exists():
                    x=np.load(raw);obs=Obs(q=x['q'],rgb={k:x[k] for k in x.files if k!='q'},instruction='');input_kind='raw_policy_packet';input_hash=sha(raw)
                else:
                    rgb={k:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{k}/rgb'][frame],np.uint8).tobytes())).convert('RGB')) for k in ['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']}
                    obs=Obs(q=f['robot/qpos'][frame],rgb=rgb,instruction='');input_kind='recorded_JPEG_same_input_tick';input_hash=None
                observer=Observer();begin=time.monotonic();out,report=observer.observe(obs,geometry,names,tick);elapsed=time.monotonic()-begin
                truth=labels['C'][frame,1];errors=[float(np.linalg.norm(np.asarray(v['center'])-truth)) for v in out]
                rows.append(dict(card=c['id'],tick=tick,input_kind=input_kind,input_sha256=input_hash,source_recording=str(src.relative_to(PROJECT)),source_frame=frame,candidates=out,report=report,offline_errors_m=errors,elapsed_s=elapsed))
                print(c['id'],tick,input_kind,report['domain'],[round(e*1000,1) for e in errors],flush=True)
    def plain(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    unique=[r for r in rows if r['report']['domain']=='unique_supported_hypothesis']
    result=dict(rows=rows,spec_sha256=sha(path),unique_rows=len(unique),unique_cards=len({r['card'] for r in unique}),large_error_unique_rows=sum(r['offline_errors_m'][0]>.018 for r in unique),simulation_calls=0,scope=spec['scope'])
    write(SP/'observer_independent_v2_probe.json',json.loads(json.dumps(result,default=plain)))

if __name__=='__main__':main()
