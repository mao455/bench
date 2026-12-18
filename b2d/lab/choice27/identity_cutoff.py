"""Independent raw-RGB and history cutoff verification for shape identity."""
import hashlib,sys
import numpy as np
import h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES
from .identity_boundary import screen,comparison
from .warm_capture_cutoff import equivalent as base_equivalent


def equivalent(a,b):
    def plain(x):
        if isinstance(x,dict):return {k:plain(v) for k,v in x.items()}
        if isinstance(x,(list,tuple)):return [plain(v) for v in x]
        if hasattr(x,'tolist'):return x.tolist()
        return x
    return base_equivalent(plain(a),plain(b))


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
    directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory));from golf_memory import SphereMemory;sys.path.pop(0)
    g=Geometry();new=SphereMemory();bad=[];checked=0;predictions=0
    names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    for e in ev:
        if e['skill_event'] not in ('choice27_identity_observation','choice27_identity_prediction'):continue
        t=e['input_cutoff_tick'];fail=[]
        if not np.array_equal(np.asarray(e['q_measured']),q[t]):fail.append('measured_input')
        if any(x['tick']>t for x in e['old_history']+e['shape_history']):fail.append('future_history')
        if not e['before_divergent_action']:fail.append('late_prediction')
        old=SphereMemory();old.tracks=e['old_history'];old_selected=old.select(t,np.asarray(e['anchor_m']))
        if e['skill_event']=='choice27_identity_observation':
            path=run/'audit'/e['raw_RGB_artifact'];image=np.asarray(Image.open(path).convert('RGB'))
            if hashlib.sha256(image.tobytes()).hexdigest()!=e['raw_RGB_sha256']:fail.append('raw_RGB_hash')
            poses=g.poses(dict(zip(names,map(float,q[t]))));plane=None if e['support_plane'] is None else np.asarray(e['support_plane'])
            candidates,decisions=screen(image,g,poses,plane)
            if not equivalent(candidates,e['shape_candidates']) or not equivalent(decisions,e['proposal_decisions']):fail.append('raw_RGB_or_robot_screen')
            fresh=new.update(t,candidates,np.asarray(e['anchor_m']));checked+=1
            if not equivalent(new.tracks,e['shape_history']):fail.append('shape_history_update')
        else:
            fresh=new.select(t,np.asarray(e['anchor_m']));predictions+=1
            if not np.array_equal(np.asarray(e['previous_target']),a[t-1]):fail.append('issued_input')
        if not equivalent(old_selected,e['old_selected']) or not equivalent(fresh,e['shape_selected']):fail.append('history_selection')
        result=comparison(old_selected,fresh)
        if not equivalent(result,e):fail.append('comparison')
        future_old=None if old_selected is None else dict(old_selected,future_object=[999]*3,future_score=True)
        if comparison(future_old,fresh)!=result:fail.append('future_mutation')
        if fail:bad.append(dict(tick=t,event=e['skill_event'],failures=fail))
    out=dict(card=cid,status='verified' if not bad else 'mismatch',raw_RGB_updates=checked,predictions=predictions,mismatches=bad,
             source_sha256=sha(run/'policy.log'),scope='Lossless actual current RGB, measured q, nominal geometry and recorded legal stereo plane; reconstruct new history from beginning. Future score/object fields ignored. Plane estimation itself is inherited and not newly certified as true geometry.')
    write(SP/f'{cid}_identity_cutoff.json',out);return out


if __name__=='__main__':
    for cid in sys.argv[1:]:print(audit(cid))
