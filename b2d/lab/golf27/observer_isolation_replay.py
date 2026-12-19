"""Apply the runtime isolation screen to every historical surviving proposal."""
import sys,io,json
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
    root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1';sys.path.insert(0,str(root))
    from stereo_surface import StereoSurface
    from surface_isolation import filter_candidates
    source=SP/'observer_domain_replay.json';previous=read(source);rows=[]
    spec=SP/'evidence/observer_isolation_spec.json';value=dict(source_sha256=sha(source),function_sha256=sha(root/'surface_isolation.py'),prediction='partial large-object patches fail the surrounding-support condition; true isolated sphere retained',criterion='support within12mm in80percent of measured ring and6of8angular sectors',scope='historical counterexample repair, not independent validation')
    if spec.exists() and read(spec)!=value:raise ValueError('Isolation spec drift')
    if not spec.exists():write(spec,value)
    for row in previous['rows']:
        if not row['candidates']:rows.append(row);continue
        c=read(SP/'cards'/f'{row["card"]}.json');run=LAB/'runs'/c['run_id'];tick=row['tick'];raw=run/'audit/observations'/f'{c["episodes"][0]}_{tick+1}.npz'
        if raw.exists():
            x=np.load(raw);left=x['cam_stereo_left'];right=x['cam_stereo_right']
        else:
            src=next((run/'recordings').rglob('*.hdf5'))
            with h5py.File(src) as f:
                left,right=[np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][max(0,tick-1)],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']]
        surface=StereoSurface();surface.detect(left,right)
        if surface.last_surface is None:
            candidates=[];report=dict(row['report'],domain='unknown',reason='recomputed_surface_missing')
        else:candidates,report=filter_candidates(row['candidates'],row['report'],surface.last_surface)
        errors=[row['offline_errors_m'][next(i for i,old in enumerate(row['candidates']) if old['center']==item['center'])] for item in candidates]
        rows.append(dict(row,candidates=candidates,report=report,offline_errors_m=errors));print(row['card'],tick,report['domain'],[round(v*1000,1) for v in errors],flush=True)
    unique=[r for r in rows if r['report']['domain']=='unique_supported_hypothesis'];bad=[r for r in unique if r['offline_errors_m'][0]>.018]
    result=dict(rows=rows,spec_sha256=sha(spec),unique_rows=len(unique),unique_cards=len({r['card'] for r in unique}),large_error_unique_rows=len(bad),simulation_calls=0,scope='same historical proposal replay; not an independent validation or closed-loop result')
    def plain(x):
        if isinstance(x,np.generic):return x.item()
        if isinstance(x,np.ndarray):return x.tolist()
        raise TypeError(type(x))
    write(SP/'observer_isolation_replay.json',json.loads(json.dumps(result,default=plain)));print({k:v for k,v in result.items() if k!='rows'})

if __name__=='__main__':main()
