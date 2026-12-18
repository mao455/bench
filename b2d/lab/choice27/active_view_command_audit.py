"""Reconstruct the same-input original Capture command at a live view decision."""
import sys
from types import SimpleNamespace
import h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);predictions=[e for e in ev if e['skill_event']=='choice27_active_view_prediction'];rows=[]
    if not predictions:return dict(card=cid,status='not_reached',rows=[])
    sys.path.insert(0,str(CANDIDATES/c['option']))
    from geometric_capture import Capture
    from robot import Robot
    from routes import Routes
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));prior=read(CANDIDATES/c['option']/'capture_prior.json');source=next((root/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:
        for e in predictions:
            t=e['input_cutoff_tick'];s=e['capture_state'];d=s['detector_selected'];d=None if d is None else dict(d,center=np.asarray(d['center']))
            detector=SimpleNamespace(plane=None if s['plane'] is None else np.asarray(s['plane']),memory=SimpleNamespace(select=lambda *args:d),update=lambda *args:d)
            p=SimpleNamespace(t=t+1,robot=robot,routes=routes,layout=layout,last_target=np.asarray(e['previous_target'],np.float32),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),act_queries=0,measured_step=0.,event=lambda *args,**kwargs:None)
            obs=Obs(q=f['robot/qpos'][t],rgb={},instruction='');cap=Capture(p,obs);cap.R=np.asarray(s['R']);cap.local=np.asarray(s['local']);cap.goal=np.asarray(s['goal']);cap.hand=dict(s['hand']);cap.C=np.asarray(s['center']);cap.Ctick=s['center_tick'];cap.phase=s['phase'];cap.age=s['age']-1;cap.total=s['total']-1;cap.view_tried=True;cap.yaw_decided=True;cap.integrator_announced=True
            parent=cap.step(obs);actual=f['action/commanded'][t];delta=abs(parent-actual);j=int(np.argmax(delta))
            # Disabling this already-decided view is the sole counterfactual;
            # no extra live ACT call or detector update occurs.
            rows.append(dict(tick=t,enabled=e['enabled'],selected=e['selected'] is not None,original_command=parent.tolist(),actual_command=actual.tolist(),max_same_input_command_difference_rad=float(delta[j]),joint=layout.names[j],original_phase=cap.phase,original_done=cap.done))
    out=dict(card=cid,status='verified',rows=rows,source_sha256=sha(source),scope='Actual production Capture.step with the logged current legal state and exact q/previous command; original view-disabled path. This is command attribution, not matched counterfactual physics.')
    write(SP/f'{cid}_active_view_command_audit.json',out);return out

if __name__=='__main__':print(audit(sys.argv[1]))
