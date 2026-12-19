"""Freeze geometry screens before joining independent audit positions."""
import sys,json,time
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import Obs
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
    root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1';sys.path.insert(0,str(root))
    from raised_identity_v2 import Observer
    cards=['G001','G005','G007','G010','G013','G015','G017','G018','G021','G022','G023','G024']
    freeze=SP/'evidence/raised_identity_v2_probe_spec.json'
    if not freeze.exists():write(freeze,dict(cards=cards,ticks=[0,19,39],source_sha256=sha(root/'raised_identity_v2.py'),thresholds=dict(cap_above_ring_m=[.010,.060],ring_abs_m=.012,sphere_residual_m=.012),prediction='true raised neutral sphere remains while planar texture circles fail cap/ring test',negative='lost true sphere or remaining ambiguous/false identities requires another representation; no online admission merely from this screen',new_unseen_video_cards=[],scope='same-input deterministic implementation correction; not blind evaluation',training=0,simulation_calls=0))
    if read(freeze)['source_sha256']!=sha(root/'raised_identity_v2.py'):raise ValueError('Probe changed after preregistration')
    geometry=Geometry();rows=[]
    for cid in cards:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];labels=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')
        for suffix in [1,20,40]:
            path=run/'audit/observations'/f'{c["episodes"][0]}_{suffix}.npz';x=np.load(path);obs=Obs(q=x['q'],rgb={k:x[k] for k in x.files if k!='q'},instruction='');observer=Observer();start=time.monotonic();out,report=observer.observe(obs,geometry,names,suffix-1);elapsed=time.monotonic()-start
            truth=labels['C'][max(0,suffix-2),1];errors=[float(np.linalg.norm(v['center']-truth)) for v in out]
            rows.append(dict(card=cid,tick=suffix-1,input_sha256=sha(path),candidates=out,report=report,offline_errors_m=errors,elapsed_s=elapsed))
            print(cid,suffix-1,report['domain'],[round(v*1000,1) for v in errors],flush=True)
    def plain(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    write(SP/'raised_identity_v2_probe.json',json.loads(json.dumps(dict(rows=rows,spec_sha256=sha(freeze),simulation_calls=0,labels_joined_after_estimation=True),default=plain)))

if __name__=='__main__':main()
