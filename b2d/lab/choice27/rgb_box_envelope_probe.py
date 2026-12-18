"""Read-only active-view screening with an RGB-derived uncertain box envelope."""
import io,sys
import fcl,h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];sys.path.insert(0,str(CANDIDATES/c['option']));from stereo_surface import StereoSurface
 ev=events(run,c['episodes'][0]);anchor=next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis');plan=read(SP/f'{cid}_align_view_path_probe.json');names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];source=next((run/'recordings').rglob('*.hdf5'));observations=[];detector=StereoSurface()
 with h5py.File(source) as f:
  q=f['robot/qpos'][plan['tick']].astype(float)
  for t in range(max(1,anchor['tick']-2),anchor['tick']+1):
   rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']};d,_=detector.box(rgb['cam_stereo_left'],rgb['cam_stereo_right'])
   if d is not None:observations.append(dict(tick=t,center_m=d['center'].tolist(),dimensions_m=d['dimensions_m'],rim_m=d['rim_above_support_m']))
 if len(observations)<3:print(cid,'missing3initialboxestimates');return
 side=max(max(x['dimensions_m']) for x in observations)+.08;rim=max(x['rim_m'] for x in observations);height=rim+.08;center=np.asarray(anchor['center']).copy();center[2]-=rim/2;box=fcl.CollisionObject(fcl.Box(side,side,height),fcl.Transform(np.eye(3),center));g=Geometry();rows=[]
 for candidate in plan['rows']:
  if not candidate.get('original_constraints') or candidate['view_gain']<=0:continue
  target=np.asarray(candidate['target']);steps=max(1,int(np.ceil(np.max(abs(target-q))/.02)));clear=True;minimum=100.;first=None
  for u in np.linspace(0,1,steps+1):
   poses=g.poses(dict(zip(names,q+u*(target-q))))
   for name,body in zip(g.names,g.models):
    if name.startswith(('left_','L_')):continue
    p=poses[name];obj=fcl.CollisionObject(body,fcl.Transform(p[:3,:3],p[:3,3]));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(),res);gap=0. if res.is_collision else max(0.,float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult())));minimum=min(minimum,gap)
    if res.is_collision:clear=False;first=first or dict(fraction=float(u),link=name)
  rows.append(dict(candidate,box_envelope_clear=clear,box_envelope_gap_mm=minimum*1000,first_overlap=first))
 eligible=[x for x in rows if x['box_envelope_clear']];selected=max(eligible,key=lambda x:(x['view_gain'],-x['nominal_ticks'])) if eligible else None
 result=dict(card=cid,tick=plan['tick'],observations=observations,box_source_tick=anchor['tick'],nominal_box_center_m=center.tolist(),envelope_size_m=[side,side,height],error_band_m=.04,rows=rows,selected=selected,source_sha256=sha(source),scope='Initial legal stereo RGB only; stored live anchor center plus3recomputed dimensions,40mm original positional band. Conservative square removes unknown yaw; full solid box excludes interior for empty-hand view motion. JPEG reconstruction is not exact live input. No native geometry, pose, contacts or scores used; stale box remains a hypothesis.')
 write(SP/f'{cid}_rgb_box_envelope_probe.json',result);print(cid,'envelope',[side,side,height],'eligible',len(eligible),'selected',None if selected is None else {k:selected[k] for k in ['offset_m','view_gain','box_envelope_gap_mm']},flush=True)


if __name__=='__main__':
 for cid in sys.argv[1:]:probe(cid)
