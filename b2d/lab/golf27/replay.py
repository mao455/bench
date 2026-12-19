"""Stop-at-first-fork production replay, without ACT/detector reruns or simulation."""
import sys,numpy as np
from types import SimpleNamespace
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP
OLD=LAB/"studies/attempt27"
H=LAB/"studies/handoff27"
from b2d.lab.handoff27.shape_admission import boundary

def replay(cid,G,Robot,Preshape,Candidate):
    c=read(OLD/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=events(run,c['episodes'][0]);shape_events={e['tick']:e for e in ev if e['skill_event']=='choice27_preshape_command'};layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};shape=Preshape();child_shape=Candidate();logged_shape=Candidate();logging_checks=[];robot=Robot(URDF);checks=[];first=None
    for t,e in sorted(shape_events.items()):
        row=layers.get(t)
        if row is None:continue
        p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=G),robot=robot,t=t+1,last_target=np.asarray(row['last_command']),event=lambda *args,**kwargs:None)
        obs=Obs(q=np.asarray(row['q']),rgb={},instruction='');nominal=np.asarray(e['preoverride_nominal']);raw=np.asarray(e['raw_ACT_proposal']);parent=shape.step(p,obs,nominal.copy(),raw).astype(np.float32);candidate,report=boundary(p,obs,nominal,parent);candidate=candidate.astype(np.float32);actual_child=child_shape.step(p,obs,nominal.copy(),raw).astype(np.float32);assert np.array_equal(candidate,actual_child), (cid,t,'production candidate mismatch')
        from b2d.lab.handoff27 import shape_admission
        from .service import observe_boundary
        saved=[];original_boundary=shape_admission.boundary
        try:
            shape_admission.boundary=observe_boundary(original_boundary,lambda p,v:saved.append(v))
            logged=logged_shape.step(p,obs,nominal.copy(),raw).astype(np.float32)
        finally:shape_admission.boundary=original_boundary
        assert np.array_equal(logged,actual_child),(cid,t,'instrumentation changed command')
        logging_checks.append(dict(tick=t,exact_output_equal=True,boundary_calls=len(saved),extra_ACT_calls=0))
        error=float(abs(parent-np.asarray(row['issued'])).max());delta=float(abs(parent-candidate).max());checks.append(dict(tick=t,parent_reconstruction_error_rad=error,difference_rad=delta,gate=report))
        if delta>1e-7:
            first=dict(tick=t,difference_rad=delta,changed_joints=[dict(name=name,parent=float(parent[i]),candidate=float(candidate[i])) for i,name in enumerate(layout.names) if abs(parent[i]-candidate[i])>1e-7]);break
    original=read(H/'records'/f'attempt27_{cid}.json');fault=original.get('joint60_data',{}).get('first_formal');error=max((r['parent_reconstruction_error_rad'] for r in checks),default=None)
    out=dict(card=cid,instrumentation_checks=logging_checks,checks=checks,arrival_frames=len(checks),first_command=first,maximum_parent_reconstruction_error_rad=error,verified_same_input_fork=bool(first is not None and error is not None and error<=1e-6),first_formal_violation_step=None if fault is None else fault['physics_step'],lead_physics_steps=None if first is None or fault is None else fault['physics_step']-3*first['tick'],legal_inputs_only=True,ACT_calls=0,extra_detector_calls=0,child_dynamics='not run; positive temporal lead is an opportunity, not proof of enough actual child motion',source='frozen production Preshape plus shared runtime boundary on actual legal preoverride command/q/history; stop at first fork')
    write(SP/'replays'/f'{cid}_shape_entry.json',out);print(cid,len(checks),None if first is None else first['tick'],error,out['lead_physics_steps'],flush=True);return out

def main():
    parent=PROJECT/'research/work/attempt27/B/rep1/support_source_v1';sys.path.insert(0,str(parent));from preshape import Preshape
    from robot import Robot
    import importlib.util
    path=PROJECT/'research/work/handoff27/B/rep1/shape_entry_ablation_v1/preshape.py';spec=importlib.util.spec_from_file_location('handoff27_candidate_preshape',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);Candidate=module.Preshape
    G=Geometry();(SP/'replays').mkdir(exist_ok=True);ids=['A022']+[c for block in read(OLD/'S009_locked_blocks.json')['blocks'] for c in block];rows=[replay(c,G,Robot,Preshape,Candidate) for c in ids]
    out=dict(allocations=len(rows),with_verified_fork=sum(r['verified_same_input_fork'] for r in rows),before_first_formal=sum(r['verified_same_input_fork'] and r['lead_physics_steps'] is not None and r['lead_physics_steps']>0 for r in rows),at_least_two_ticks_lead=sum(r['verified_same_input_fork'] and r['lead_physics_steps'] is not None and r['lead_physics_steps']>=6 for r in rows),not_reached=[r['card'] for r in rows if r['arrival_frames']==0],reconstruction_failed=[r['card'] for r in rows if r['maximum_parent_reconstruction_error_rad'] is not None and r['maximum_parent_reconstruction_error_rad']>1e-6],records=rows,helper_sha256=sha(PROJECT/'b2d/lab/handoff27/shape_admission.py'),simulation_budget=0,causal_control_benefit=False,actual_candidate_class_replayed=True)
    write(SP/'shape_replay_coverage.json',out);print({k:v for k,v in out.items() if k!='records'},flush=True)
if __name__=='__main__':main()
