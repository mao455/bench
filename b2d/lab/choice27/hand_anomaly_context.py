"""Locate both hands' first physical excursions and the real command owner."""
import sys
import numpy as np
from b2d.lab.core import LAB, read, lines, write
from b2d.lab.reach27.geometry import events, Geometry
from .state import SP
from .residual_boundary import ResidualWatch

def inspect(cid):
    root=SP if cid.startswith('C') else LAB/'studies/reach27'
    card=read(root/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
    trace=[x for x in lines(run/'audit/action_trace.jsonl') if x['episode']==ep]
    q=np.array([r['qpos_post_step'] for r in trace]);a=np.array([r['full_target'] for r in trace])
    ex=np.maximum(np.maximum(np.asarray(layout['lower'])-q,q-np.asarray(layout['upper'])),0)
    ev=events(run,ep);dec={e['tick']:e for e in ev if e['skill_event']=='decision'};rows=[]
    for side in ['right','left']:
        ids=[i for i,n in enumerate(names) if n.startswith(side+'_finger')]
        bad=np.flatnonzero(ex[:,ids].max(1)>.005)
        if not len(bad):rows.append(dict(side=side,first_excess=None));continue
        first=int(bad[0]);j=ids[int(np.argmax(ex[first,ids]))]
        peak_index,jlocal=np.unravel_index(ex[:,ids].argmax(),ex[:,ids].shape)
        t=trace[first]['physics_step']//3
        context=[]
        for i in range(max(0,first-9),min(first+10,len(trace))):
            tick=trace[i]['physics_step']//3
            d=dec.get(tick,{})
            context.append(dict(physics_step=trace[i]['physics_step'],tick=tick,joint=names[j],
                                q_rad=float(q[i,j]),target_rad=float(a[i,j]),excess_rad=float(ex[i,j]),
                                command_owner=d.get('actor',d.get('mode')),phase=d.get('skill_phase',d.get('mode'))))
        rows.append(dict(side=side,first_excess_physics_step=trace[first]['physics_step'],first_joint=names[j],
                         first_owner=dec.get(t,{}),peak_joint=names[ids[jlocal]],peak_excess_rad=float(ex[peak_index,ids[jlocal]]),
                         peak_physics_step=trace[peak_index]['physics_step'],context=context))
    result=dict(card=cid,rows=rows,scope='Original60Hz encoder/issued target and policy event ownership. No contact-force attribution.')
    write(SP/f'{cid}_hand_anomaly_context.json',result)
    print(cid,[{k:v for k,v in r.items() if k not in ['context','first_owner']} for r in rows])

if __name__=='__main__':
    for cid in sys.argv[1:]:inspect(cid)
