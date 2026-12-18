"""Offline phase attribution and legal nominal thumb-shape counterexamples."""
import sys
import h5py
import numpy as np
from b2d.lab.core import PROJECT, LAB, read, write, lines
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP, CANDIDATES


def inspect(cid):
    sys.path.insert(0, str(CANDIDATES/'distal_preshape_v8r'))
    from tracking_guard import checked
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
    trace=[r for r in lines(run/'audit/action_trace.jsonl') if r['episode']==ep]
    actual=np.array([r['qpos_post_step'] for r in trace]);issued=np.array([r['full_target'] for r in trace])
    ticks=np.array([r['physics_step']//3 for r in trace])
    ex=np.maximum(np.maximum(np.array(layout['lower'])-actual, actual-np.array(layout['upper'])),0)
    ev=events(run,ep);start=next(e['tick'] for e in ev if e['skill_event']=='choice27_preshape_trigger')
    finish=next((e['tick'] for e in ev if e['skill_event']=='choice27_preshape_finished'),int(ticks[-1])+1)
    summaries=[]
    for label,a,b in [('prefix',0,start),('preshape',start,finish+1),('after_preshape',finish+1,int(ticks[-1])+1)]:
        subset=np.flatnonzero((ticks>=a)&(ticks<b))
        for group,ids in [('right_thumb',[i for i,n in enumerate(names) if n.startswith('right_finger1_')]),('right_nonthumb_distal',[i for i,n in enumerate(names) if any(n==f'right_finger{k}_joint{j}' for k in range(2,6) for j in [3,4])]),('left_hand',[i for i,n in enumerate(names) if n.startswith('left_finger')])]:
            if not len(subset):continue
            e=ex[np.ix_(subset,ids)];ii,jj=np.unravel_index(e.argmax(),e.shape);i=subset[ii];j=ids[jj];bad=np.flatnonzero(e.max(1)>.005)
            summaries.append(dict(phase=label,window_ticks=[a,b],group=group,peak_excess_rad=float(e[ii,jj]),peak_physics_step=trace[i]['physics_step'],joint=names[j],q_rad=float(actual[i,j]),target_rad=float(issued[i,j]),first_over005_physics_step=None if not len(bad) else trace[subset[bad[0]]]['physics_step']))
    g=Geometry();thumb=[names.index(f'right_finger1_joint{j}') for j in range(1,5)];rows=[]
    def features(vector):
        poses=g.poses(dict(zip(names,map(float,vector))));points=[]
        for name,(v,_) in zip(g.names,g.meshes):
            if name.startswith('right_finger1_'):points.append(v@poses[name][:3,:3].T+poses[name][:3,3])
        return dict(thumb_low_mm=float(np.concatenate(points)[:,2].min()*1000),thumb_tip_m=poses['right_finger1_tip_link'][:3,3].tolist(),palm_m=poses['right_palm_link'][:3,3].tolist(),thumb_q_rad=vector[thumb].tolist())
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in range(start,min(start+51,len(f['robot/qpos'])),5):
            q=f['robot/qpos'][tick];a=f['action/commanded'][tick];alternatives=[]
            for j3,j4 in [(.3,.3),(.6,.5),(.9,.5)]:
                target=a.copy();target[thumb[2:]]=[j3,j4];valid,bad,count=checked(g,names,q,target)
                alternatives.append(dict(shape_rad=[j3,j4],within_joint_bounds=bool(np.all(target>=layout['lower']) and np.all(target<=layout['upper'])),nominal_M_path_clear=valid,blocking_pairs=bad,path_samples=count,**features(target)))
            rows.append(dict(tick=tick,measured=features(q),issued=features(a),alternatives=alternatives))
    out=dict(card=cid,phase_summaries=summaries,thumb_counterexamples=rows,scope='Original60Hz measured joints and issued targets; alternative thumb shapes use legal recorded q/commands and nominal URDF only. Full shape is a numerical endpoint/path probe, not an executed slew. M excludes table, box and same-hand internals; no native-contact attribution.')
    write(SP/f'{cid}_preshape_phase_probe.json',out)
    print(cid,summaries)
    for r in rows[::2]:print(cid,r['tick'],'thumb low measured/issued/alternatives mm',r['measured']['thumb_low_mm'],r['issued']['thumb_low_mm'],[(a['shape_rad'],a['thumb_low_mm'],a['nominal_M_path_clear']) for a in r['alternatives']])


if __name__=='__main__':
    for cid in sys.argv[1:]:inspect(cid)
