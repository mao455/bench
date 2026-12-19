"""All existing preselected current ACT query inputs, now with wrist silhouettes."""
import sys
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP
from .observations_v2 import load_current

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));root=PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1';sys.path.insert(0,str(root));from robot import Robot
    from wrist_sphere_v3 import observe
    robot=Robot(URDF);geometry=Geometry();prior=read(root/'wrist_nominal_prior_v2.json');source=SP/'action_calibrated_v2_probe.json';old=read(source);spec=SP/'evidence/wrist_sphere_v3_spec.json';value=dict(source_sha256=sha(source),observer_sha256=sha(root/'wrist_sphere_v3.py'),prior_sha256=sha(root/'wrist_nominal_prior_v2.json'),selection='all140 predeclared ACT query slots; not reached and absent calibration remain unknown; no selection by prior detector success or truth',prediction='a current wrist silhouette adds metric target evidence when fixed-camera calibration is ambiguous; competing outcome: mount jitter and partial contours remain too uncertain',simulation_calls=0)
    if spec.exists() and read(spec)!=value:raise ValueError('Wrist spec drift')
    if not spec.exists():write(spec,value)
    out=[]
    for cid in sorted({r['card'] for r in old['rows']}):
        card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');src=next((run/'recordings').rglob('*.hdf5'));labels=np.load(SP/'signals'/f'{run.name}_{card["episodes"][0]}.npz')
        with h5py.File(src) as f:
            for r in [r for r in old['rows'] if r['card']==cid]:
                if r['status']=='not_reached':out.append(dict(card=cid,status='not_reached',query_offset=r['query_offset']));continue
                t=r['tick'];obs,alignment=load_current(run,card['episodes'][0],t,f);cal=r['observation_report'].get('calibration');anchor=r['goal_prior'].get('center_m');support=None if cal is None else cal['plane_corrected'][2]-.75;hypotheses,report=observe(obs,robot,geometry,layout['active_joint_names'],prior,anchor,support);det=hypotheses[0] if len(hypotheses)==1 else None;error=None if det is None else float(np.linalg.norm(np.array(det['center'])-labels['C'][t,1]));out.append(dict(card=cid,tick=t,status='observed' if det else 'unknown',detection=det,report=report,hypotheses=hypotheses,alignment=alignment,offline_error_m=error));print(cid,t,'error_mm',None if error is None else round(error*1000,1),flush=True)
    observed=[r for r in out if r['status']=='observed'];result=dict(spec_sha256=sha(spec),rows=out,observed_rows=len(observed),observed_cards=len({r['card'] for r in observed}),over18mm=sum(r['offline_error_m']>.018 for r in observed),simulation_calls=0,extra_ACT_calls=0)
    write(SP/'wrist_sphere_v3_probe.json',result);print({k:v for k,v in result.items() if k!='rows'},flush=True)

if __name__=='__main__':main()
