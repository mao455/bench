"""Real candidate suffix, recorded parent output and current legal input packets.

The baseline command is an actual issued recorded command, not a recomputed ACT
output. This verifies a production suffix fork, never full-parent or same-state
closed-loop reproduction. JPEG images are not bit-exact original RGB packets.
"""
import sys,json
from types import SimpleNamespace
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP,candidate_hash
from .observations_v2 import load_current

class RecordedChunk:
    def __init__(self,value):self.value=value
    def detach(self):return self
    def cpu(self):return self
    def numpy(self):return self.value


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_silhouette_v1';sys.path.insert(0,str(root))
    from controller import Policy,Parent
    import importlib.util
    reference_root=PROJECT/'research/work/golf27/B/rep1/mesh_segment_v1';module_spec=importlib.util.spec_from_file_location('golf27_reference_suffix',reference_root/'controller.py');module=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(module);Reference=module.Policy
    from robot import Robot
    from calibration_memory import CalibrationMemory
    from stereo_pair_silhouette import Observer
    from stereo_cap_cached import Observer as ReferenceObserver
    source=SP/'evidence/silhouette_probe_spec.json';selected=read(source)['query_slots'];geometry=Geometry();robot=Robot(URDF);spec=SP/'evidence/silhouette_pair_suffix_spec.json';value=dict(candidate_sha256=candidate_hash(root),reference_candidate_sha256=candidate_hash(reference_root),query_source_sha256=sha(source),selection='all frozen silhouette observer development query slots; evaluate chronologically and stop each card at its first real final-command fork; no outcome selection',scope='actual production controller outer layer, replayed live parent command and logged current-query model chunk; full parent not reconstructed, no candidate dynamics',simulation_calls=0)
    if spec.exists() and read(spec)!=value:raise ValueError('Suffix spec drift')
    if not spec.exists():write(spec,value)
    rows=[];original=Parent.act
    def fixed_parent(self,obs):self.act_queries+=1;return self.replay_parent_command[None,:].copy()
    Parent.act=fixed_parent
    try:
        for cid in sorted({r['card'] for r in selected}):
            card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));events=lines(run/'audit/attempt27_layers.jsonl');by_tick={e['tick']:e for e in events};src=next((run/'recordings').rglob('*.hdf5'));p=Policy.__new__(Policy);p.layout=layout;p.robot=robot;p.routes=SimpleNamespace(geometry=geometry);p.mesh_grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];p.mesh_wrist_prior=read(root/'wrist_nominal_prior_v2.json');p.mesh_memory=CalibrationMemory();p.mesh_stereo=Observer();p.mesh=None;p.mesh_attempted=False;p.mesh_previous_center=None;p.mesh_last_plan_tick=None;p.mesh_last_plan_state=None;p.act_queries=0;p.golf_local=np.array(read(root/'capture_prior.json')['held_center_local_m']);p.component=read(root/'act_component.json');notes=[];p.event=lambda name,**kw:notes.append(dict(event=name,**kw));cursor=0;first=None;checks=0;attempts=[]
            with h5py.File(src) as f:
                for item in [r for r in selected if r['card']==cid and 'tick' in r]:
                    t=item['tick'];e=by_tick[t];state=e['legal_controller_state_before_observe']
                    while cursor<len(events) and events[cursor]['tick']<=t:
                        old=events[cursor];p.mesh_memory.update(old['legal_controller_state_before_observe'].get('support_source',{}),old['tick']);cursor+=1
                    p.t=t+1;p.last_target=np.array(e['last_command']);p.replay_parent_command=np.array(e['issued'],np.float32);p.B=None if state.get('B') is None else np.array(state['B']);p.downstream=state.get('downstream',False);p.bridge_done=state.get('bridge_done',False);p.owned=state.get('owned',False);p.downstream_stopped=False
                    ss=state.get('support_source',{});p.support_source=SimpleNamespace(observed=ss.get('observed'),calibration=ss.get('calibration'))
                    chunk=np.load(run/e['ACT_network_output']['file']);p.actor=SimpleNamespace(all_actions=RecordedChunk(chunk['normalized']),post_process=lambda x,v=chunk['denormalized']:v);obs,alignment=load_current(run,card['episodes'][0],t,f,e['q']);notes.clear();before=p.act_queries
                    reference=Reference.__new__(Reference);reference.__dict__=p.__dict__.copy();reference.mesh=None;reference.mesh_attempted=False;reference.mesh_last_plan_tick=None;reference.mesh_last_plan_state=None;reference.mesh_stereo=ReferenceObserver();reference_notes=[];reference.event=lambda name,**kw:reference_notes.append(dict(event=name,**kw));reference_target=Reference.act(reference,obs)[0];target=Policy.act(p,obs)[0];checks+=1
                    if p.act_queries-before!=1:raise RuntimeError('Candidate changed ACT query count in suffix replay')
                    delta=float(np.max(abs(target-reference_target)));attempts.append(dict(tick=t,final_difference_rad=delta,domain_events=[n for n in notes if n['event']=='mesh27_domain'],alignment=alignment,controller_active=bool(p.mesh is not None and p.mesh.active)))
                    if delta>1e-7:
                        first=dict(tick=t,maximum_difference_rad=delta,changed_joints=[layout.names[i] for i in np.flatnonzero(abs(target-reference_target)>1e-7)],controller_active=bool(p.mesh is not None and p.mesh.active),stage=None if p.mesh is None else p.mesh.route['waypoints'][p.mesh.index]['name'],parent_command=reference_target.tolist(),shared_recorded_parent_command=p.replay_parent_command.tolist(),reference_active=bool(reference.mesh is not None and reference.mesh.active),reference_notes=reference_notes,candidate_command=target.tolist(),alignment=alignment);break
                    if reference.mesh is not None or p.mesh is not None:break
            # Join privileged failure timing only after the command evaluation.
            record=read(SP/'records'/f'golf27_{cid}.json');fault=record['joint60_data']['first_formal'];lead=None if first is None or fault is None else fault['physics_step']-3*first['tick'];row=dict(card=cid,checks=checks,first_command=first,lead_physics_steps=lead,attempts=attempts,baseline_command_source='recorded issued command; independent parent recomputation UNKNOWN',production_function='controller.Policy.act',extra_ACT_calls=0);rows.append(row);print(cid,'fork',None if first is None else first['tick'],'active',None if first is None else first['controller_active'],'lead',lead,flush=True)
    finally:Parent.act=original
    def plain(v):
        if isinstance(v,np.ndarray):return v.tolist()
        if isinstance(v,np.generic):return v.item()
        raise TypeError(type(v))
    result=dict(kind='same_input_production_suffix',spec_sha256=sha(spec),candidate_sha256=candidate_hash(root),reference_candidate_sha256=candidate_hash(reference_root),rows=rows,simulation_calls=0,full_parent_reconstruction='unknown_not_attempted',scope='production suffix functional change only; normal Full must still establish physical action, holding and delivery')
    write(SP/'silhouette_pair_suffix_replay.json',json.loads(json.dumps(result,default=plain)))
if __name__=='__main__':main()
