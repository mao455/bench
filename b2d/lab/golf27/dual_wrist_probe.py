"""Current legal-input observer comparison; labels are joined offline afterwards."""
import sys,json
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,candidate_hash
from .observations_v2 import load_current


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_silhouette_v1';sys.path.insert(0,str(root))
    from robot import Robot
    from calibration_memory import CalibrationMemory
    from action_goal_prior import propose
    from stereo_cap_cached import Observer as Old
    from stereo_pair_silhouette import Observer as New
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/dual_wrist_observer_v1'))
    from wrist_observer import observe as wrist
    from multi_view_gate import select
    geometry=Geometry();robot=Robot(URDF);priors=read(PROJECT/'research/work/golf27/B/rep1/dual_wrist_observer_v1/wrist_priors.json');prior=priors['right'];component=read(root/'act_component.json');local=np.array(read(root/'capture_prior.json')['held_center_local_m'])
    slots=[dict(card=r['card'],tick=r['tick']) for r in read(SP/'action_calibrated_v2_probe.json')['rows'] if 'tick' in r]
    for cid in ['G029','G032']:
        c=read(SP/'cards'/f'{cid}.json');es=events(LAB/'runs'/c['run_id'],c['episodes'][0]);start=next(e['tick']+1 for e in es if e['skill_event']=='bridge_measured_arrival')
        slots.extend(dict(card=cid,tick=t) for t in range(start,start+80,4))
    spec=dict(candidate_sha256=candidate_hash(root),observer_sha256=sha(PROJECT/'research/work/golf27/B/rep1/dual_wrist_observer_v1/wrist_observer.py'),prior_sha256=sha(PROJECT/'research/work/golf27/B/rep1/dual_wrist_observer_v1/wrist_priors.json'),query_slots=slots,scope='all earlier preselected observer queries plus first80 post-bridge ticks every4 ticks in both H008 B cards; development evidence, not independent validation',simulation_calls=0)
    path=SP/'evidence/dual_wrist_probe_spec.json'
    if path.exists() and read(path)!=spec:raise ValueError('Probe spec changed')
    if not path.exists():write(path,spec)
    rows=[]
    for cid in sorted({r['card'] for r in slots}):
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));es=lines(run/'audit/attempt27_layers.jsonl');by={e['tick']:e for e in es};memory=CalibrationMemory();cursor=0;old=Old();new=New();results=[]
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            for slot in [r for r in slots if r['card']==cid]:
                t=slot['tick'];e=by[t]
                while cursor<len(es) and es[cursor]['tick']<=t:
                    item=es[cursor];memory.update(item['legal_controller_state_before_observe'].get('support_source',{}),item['tick']);cursor+=1
                if e.get('ACT_network_output') is None:continue
                chunk=np.load(run/e['ACT_network_output']['file']);anchor,_=propose(robot,layout,chunk['denormalized'],component['training_joint_names'],local);obs,alignment=load_current(run,c['episodes'][0],t,f,e['q']);cal=memory.calibration
                a,ar=new.observe(obs,geometry,layout.names,t,cal,anchor);w,wr=wrist(obs,robot,geometry,layout.names,prior,anchor,None if cal is None else cal['plane_corrected'][2]-.75);left,left_report=wrist(obs,robot,geometry,layout.names,priors['left'],anchor,None if cal is None else cal['plane_corrected'][2]-.75);ad,ag=select(a,w,t,t,t);bd,bg=select(a,w+left,t,t,t);br=dict(stereo=ar,left=left_report,right=wr,left_hypotheses=left,right_hypotheses=w)
                results.append(dict(card=cid,tick=t,old=ad,new=bd,old_gate=ag,new_gate=bg,new_report=br,wrist_report=wr,alignment=alignment,anchor=anchor))
        # Physical labels are deliberately loaded only after the legal evaluation.
        truth=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')['C'][:,1]
        for r in results:
            for key in ['old','new']:
                r[key+'_error_m']=None if r[key] is None else float(np.linalg.norm(np.array(r[key]['center'])-truth[r['tick']]))
        rows.extend(results);print(cid,'queries',len(results),'old',sum(r['old'] is not None for r in results),'new',sum(r['new'] is not None for r in results),flush=True)
    plain=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item() if isinstance(x,np.generic) else None
    accepted=[r for r in rows if r['new'] is not None]
    result=dict(spec_sha256=sha(path),candidate_sha256=candidate_hash(root),rows=rows,queries=len(rows),accepted=len(accepted),over18mm=sum(r['new_error_m']>.018 for r in accepted),max_error_m=max((r['new_error_m'] for r in accepted),default=None),simulation_calls=0,scope='observer development only; source selection does not imply route entry, intervention or dynamic success')
    write(SP/'dual_wrist_probe.json',json.loads(json.dumps(result,default=plain)));print({k:v for k,v in result.items() if k!='rows'},flush=True)

if __name__=='__main__':main()
