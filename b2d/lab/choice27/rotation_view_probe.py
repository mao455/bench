"""Read-only existing active-view search at actual expired-after-rotation state."""
import sys
from types import SimpleNamespace
import h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from . import active_view


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];d=CANDIDATES/c['option'];sys.path.insert(0,str(d));from robot import Robot
 from routes import Routes
 from tracking_guard import checked
 ev=events(root,c['episodes'][0]);arrival=next(e for e in ev if e['skill_event']=='choice27_away_arrived');t=arrival['tick'];command=next(e for e in reversed(ev) if e['skill_event']=='choice27_independent_command' and e['tick']<t);anchor=next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis');samples=[e for e in ev if e['skill_event']=='choice27_initial_box_dimensions'][-3:];layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf)
 with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][t];last=f['action/commanded'][t-1]
 p=SimpleNamespace(t=t+1,layout=layout,robot=robot,routes=routes,last_target=last,box_anchor=np.asarray(anchor['center']),stereo_box=SimpleNamespace(samples=samples));r=active_view.plan(p,Obs(q=q,rgb={},instruction=''),np.asarray(command['sphere_m']),command['support_z_m'],checked);write(SP/f'{cid}_rotation_view_probe.json',r);print(cid,t,'before',r['before'],'selected',None if r['selected'] is None else r['selected']['offset_m'])
 for x in r['rows']:print({k:x.get(k) for k in ['offset_m','eligible','reason','environment','view_gain','nominal_ticks']})
if __name__=='__main__':probe(sys.argv[1])
