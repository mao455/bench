"""60Hz actuator/encoder alignment and independently corrected rigid sphere centers."""
import sys,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np,h5py,yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP

def audit(run,ep,window=(400,700)):
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];lo=np.array(layout['lower']);hi=np.array(layout['upper']);trace=[r for r in lines(run/'audit/action_trace.jsonl') if r['episode']==ep]
    path=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
    with h5py.File(path) as f:
        q=f['robot/qpos'][:];a=f['action/commanded'][:];pose=f['objects/obj_058_golf_ball_4/pose_world'][:];n=len(q)
    actual=np.array([r['qpos_post_step'] for r in trace]);command=np.array([r['full_target'] for r in trace]);raw=np.array([r['raw_action'] for r in trace]);steps=np.array([r['physics_step'] for r in trace]);tt=np.array([r['sim_time_s'] for r in trace]);ex=np.maximum(np.maximum(lo-actual,actual-hi),0);bad=np.flatnonzero(ex.max(1)>.005);peak,j=np.unravel_index(ex.argmax(),ex.shape)
    expected=actual[2:3*n-1:3];alignment=float(np.max(abs(q[1:len(expected)+1]-expected))) if len(expected) else None
    per_hand={side:float(ex[:,[i for i,k in enumerate(names) if k.startswith(side+'_finger')]].max()) for side in ['right','left']}
    first=None if not len(bad) else int(bad[0]);local_trace=[]
    if first is not None:
        for i in range(max(0,first-6),min(len(trace),first+10)):
            jj=int(np.argmax(ex[i]));local_trace.append(dict(physics_step=int(steps[i]),sim_time_s=float(tt[i]),joint=names[jj],q_rad=float(actual[i,jj]),command_rad=float(command[i,jj]),excess_rad=float(ex[i,jj])))
    G=Geometry();P=np.array([G.poses(dict(zip(names,map(float,x))))['right_palm_link'] for x in q]);cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());zone=next(z for z in cfg['metrics']['stages'][1]['success_condition']['conditions'] if z['type']=='object_in_container_zone');offset=np.array(zone['object_center_offset']);sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
    R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);C=np.array([R.T@(quat_rotate_vector(p,offset)-T) for p in pose]);relative=np.einsum('nji,nj->ni',P[:,:3,:3],C-P[:,:3,3]);base=C[max(0,window[0]-1),2];start,stop=window;stop=min(stop,n);lift=C[:,2]-base;good=[]
    for i in range(start,max(start,stop-9)):
        rel=relative[i:i+10];stable=bool(np.max(np.linalg.norm(rel-rel.mean(0),axis=1))<=.015);good.append(i if np.all(lift[i:i+10]>=.03) and stable else None)
    first_hold=next((i for i in good if i is not None),None)
    out=dict(run=run.name,episode=ep,source_sha256=sha(path),trace_sha256=sha(run/'audit/action_trace.jsonl'),physics_samples=len(trace),physical_step_contiguous=bool(np.all(np.diff(steps)==1)),physics_dt_s_median=float(np.median(np.diff(tt))),hdf_preaction_vs_previous_third_physical_poststep_max_rad=alignment,raw_to_full_named_mapping_max_rad=float(np.max(abs(raw-command))),first_excess_physics_step=None if first is None else int(steps[first]),peak_physics_step=int(steps[peak]),peak_joint=names[j],peak_excess_rad=float(ex[peak,j]),command_max_excess_rad=float(np.maximum(np.maximum(lo-command,command-hi),0).max()),per_hand_peak_excess_rad=per_hand,first_transition=local_trace,golf_center_offset_local_m=offset.tolist(),golf_window=list(window),golf_max_lift_mm=float(lift[start:stop].max()*1000),golf_first_sustained30mm_lift_tick=first_hold,golf_held_window_rule='>=30mm corrected center lift and <=15mm palm-local spread for10measured frames; offline only, firstball preservation and downstream handoff separately',motion=[dict(tick=i,palm_m=P[i,:3,3].tolist(),golf_m=C[i].tolist(),golf_local_m=relative[i].tolist()) for i in range(start,stop,5)],scope='60Hz poststep measured joints supplement20Hz J scores; geometric observation, not contact force')
    write(SP/'physics'/f'{run.name}_{ep}.json',out);return out
if __name__=='__main__':
    c=read(SP/'cards'/f'{sys.argv[1]}.json') if sys.argv[1].startswith('C') else read(LAB/'studies/reach27/cards'/f'{sys.argv[1]}.json');r=audit(LAB/'runs'/c['run_id'],c['episodes'][0]);print({k:v for k,v in r.items() if k not in ('motion','first_transition')})
