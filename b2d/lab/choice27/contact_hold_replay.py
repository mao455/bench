"""Actual hold helper at recorded legal preshape inputs, without a physical fork."""
import sys,contextlib
from types import SimpleNamespace
import h5py,numpy as np
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from b2d.control import JointLayout
from .state import SP,CANDIDATES,candidate_hash


def main(cid,method='contact_hold_v12'):
    sys.path.insert(0,str(CANDIDATES/method))
    from contact_hold import ContactHold
    from robot import Robot
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));ev=events(run,ep)
    commands=[e for e in ev if e['skill_event']=='choice27_preshape_command'];finish=next(e['tick'] for e in ev if e['skill_event']=='choice27_preshape_finished')
    g=Geometry();captured=[];p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=g),robot=Robot(g.path),preshape=SimpleNamespace(started=True,releasing=False,finished=False))
    p.event=lambda name,**kw:captured.append(dict(skill_event=name,tick=p.t-1,**kw))
    helper=ContactHold();rows=[]
    source=next((run/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:
        for e in commands:
            tick=e['tick'];q=f['robot/qpos'][tick];nominal=f['action/commanded'][tick].astype(float);p.last_target=f['action/commanded'][tick-1].copy();p.t=tick+1;p.preshape.releasing=e['releasing'];p.preshape.finished=tick>=finish
            action=helper.step(p,SimpleNamespace(q=q),nominal,np.asarray(e['raw_ACT_proposal']))
            rows.append(dict(tick=tick,maximum_command_difference_rad=float(np.max(abs(action-nominal)))))
    changed=[r for r in rows if r['maximum_command_difference_rad']>1e-7];trigger=next((e for e in captured if e['skill_event']=='choice27_contact_hold_trigger'),None)
    result=dict(method=method,card=cid,candidate_hash=candidate_hash(CANDIDATES/method),first_change=None if not changed else changed[0],trigger=trigger,events=captured,rows=rows,source_sha256=sha(source),legal_inputs_only=True,scope='Production helper from genuine recorded q/previous command/single rawACT proposal. After divergence later inputs remain original parent trajectory, not physical child feedback.')
    write(SP/f'{method}_{cid}_hold_replay.json',result)
    print(method,cid,'first change',result['first_change'],'trigger',None if trigger is None else trigger['tick'],'accepted',sum(e.get('accepted',False) for e in captured),flush=True)


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
