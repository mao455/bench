"""Read-only HDF5 timing/schema inspection; never use evaluation truth as policy input."""
import argparse
import json
from pathlib import Path
import h5py
import numpy as np


def inspect(path):
    report={'path':str(path.resolve()),'datasets':{},'warnings':[]}
    with h5py.File(path,'r') as f:
        def visit(name,item):
            if isinstance(item,h5py.Dataset):report['datasets'][name]={'shape':list(item.shape),'dtype':str(item.dtype)}
        f.visititems(visit)
        for name in ('robot/joint_names','meta/robot_key','meta/homing_start_sim_step'):
            if name in f:
                v=f[name][()]
                if np.asarray(v).ndim:report[name]=[x.decode() if isinstance(x,bytes) else str(x) for x in v]
                else:report[name]=v.decode() if isinstance(v,bytes) else np.asarray(v).item()
            else:report['warnings'].append('Missing '+name)
        for name in ('action/commanded','robot/qpos','time/sim_step','frame_valid'):
            if name not in f:report['warnings'].append('Missing '+name)
        if 'frame_valid' in f:
            valid=np.asarray(f['frame_valid'],dtype=bool);report['valid_frames']=int(valid.sum());report['invalid_frame_fraction']=float(1-valid.mean())
        if 'time/sim_step' in f:
            steps=np.asarray(f['time/sim_step']);report['steps_monotonic']=bool(np.all(np.diff(steps)>0))
            report['step_stride_values']=np.unique(np.diff(steps)).tolist()
            if 'meta/homing_start_sim_step' in f:
                cutoff=int(f['meta/homing_start_sim_step'][()]);report['usable_pre_homing_frames']=int(np.sum(steps<cutoff))
        report['pairing_note']='Source command then post-step observation; training loader must pair causal past observation with next command and apply explicit homing cutoff before statistics.'
        report['units_note']='Resolve each joint type from pinned URDF; HDF5 numeric dimensions alone do not establish units/order.'
    return report


def main():
    p=argparse.ArgumentParser();p.add_argument('files',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps([inspect(x) for x in a.files],indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
