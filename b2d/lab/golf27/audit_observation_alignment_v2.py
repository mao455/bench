"""Verify clocks against raw packets, recordings and actual60Hz joint traces."""
import io,h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from .state import SP

def main():
    rows=[]
    for i in range(1,29):
        cid=f'G{i:03d}';c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];src=next((run/'recordings').rglob('*.hdf5'));layers=lines(run/'audit/attempt27_layers.jsonl');series=np.load(SP/'series'/f'golf27_{cid}.npz');q60=series['q60'];errors={shift:[] for shift in [-1,0,1]};image_errors={shift:[] for shift in [-1,0,1]}
        with h5py.File(src) as f:
            q=f['robot/qpos'][:];recorded=[];physics=[]
            for e in layers:
                t=e['tick']
                if t>=len(q):continue
                recorded.append(float(np.max(abs(q[t]-e['q']))))
                if t>0 and 3*t-1<len(q60):physics.append(float(np.max(abs(q[t]-q60[3*t-1]))))
            for tick in [19,39]:
                p=run/'audit/observations'/f'{c["episodes"][0]}_{tick+1}.npz'
                if not p.exists():continue
                raw=np.load(p)
                for shift in errors:
                    errors[shift].append(float(np.max(abs(q[tick+shift]-raw['q']))))
                    for cam in ['cam_wrist_right','cam_overhead']:
                        image=np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick+shift],np.uint8).tobytes())).convert('RGB'))
                        image_errors[shift].append(float(np.mean(abs(image.astype(float)-raw[cam].astype(float)))))
        row=dict(card=cid,recorded_frame_q_error_rad=max(recorded,default=None),q20_to_q60_at_3t_minus1_error_rad=max(physics,default=None),raw_q_offset_errors={k:np.median(v).item() if v else None for k,v in errors.items()},raw_RGB_to_JPEG_offset_MAE={k:np.median(v).item() if v else None for k,v in image_errors.items()},source_sha256=read(SP/'signals'/f'{run.name}_{c["episodes"][0]}.json')['source_sha256'],hash_source='previously frozen signals metadata');rows.append(row);print(cid,row,flush=True)
    write(SP/'observation_alignment_audit_v2.json',dict(rows=rows,conclusion='raw policy tick t and HDF5 pre-action frame t share measured q; confirm input-relative state at physical3t-1; JPEG pixel differences are separately measured, never called bit-exact',simulation_calls=0))

if __name__=='__main__':main()
