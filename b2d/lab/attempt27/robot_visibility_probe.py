"""Offline screen on every locked assessment layout, before controller promotion."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import read,write,PROJECT,LAB,lines,sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP,CANDIDATES
from .signals import extract
from .robot_visibility import overhead_mask,filter_candidates

def main():
 sys.path.insert(0,str(CANDIDATES/'consensus_surface_v1'));from golf_plane import PlaneGolf,F
 planpath=SP/'robot_visibility_probe_plan.json'
 if not planpath.exists():
  cards={c['id']:c for c in lines(SP/'experiments.jsonl')};ids=[i for b in read(SP/'S009_locked_blocks.json')['blocks'] for i in b]
  write(planpath,dict(records=[dict(card=i,run=cards[i]['run_id'],episode=cards[i]['episodes'][0]) for i in ids],ticks=[385,390,395,400,405,410,415,420],dilation_pixels=3,maximum_overlap=.8,overhead_focal_pixels=F,good_error_mm=15,bad_error_mm=50,scope='all20lockedS009layouts, knownA041designcase; no video selection, truth labels only after detector/filter',function_sha256=sha(PROJECT/'b2d/lab/attempt27/robot_visibility.py')))
 plan=read(planpath);assert plan['function_sha256']==sha(PROJECT/'b2d/lab/attempt27/robot_visibility.py');g=Geometry();out=[]
 for spec in plan['records']:
  r=LAB/'runs'/spec['run'];ep=spec['episode'];x,m=extract(r,ep);observer=PlaneGolf();observer.memory.update=lambda tick,candidates,anchor:candidates;rows=[]
  with h5py.File(PROJECT/m['source']) as f:
   for t in plan['ticks']:
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_overhead','cam_stereo_left','cam_stereo_right']}
    candidates=observer.update(t,rgb,np.zeros(3));mask=overhead_mask(g,m['names'],x['q'][t],focal=F,dilation=plan['dilation_pixels']);accepted,reports=filter_candidates(candidates,mask,plan['maximum_overlap'])
    for d in reports:d['offline_error_mm']=1000*float(np.linalg.norm(np.asarray(d['center'])-x['C'][t,1]))
    rows.append(dict(tick=t,candidates=reports,robot_image_fraction=float(mask.mean())))
  out.append(dict(**spec,rows=rows));good=[v for row in rows for v in row['candidates'] if v['offline_error_mm']<=15];bad=[v for row in rows for v in row['candidates'] if v['offline_error_mm']>50];print(spec['card'],'good kept',sum(v['allowed'] for v in good),'/',len(good),'bad rejected',sum(not v['allowed'] for v in bad),'/',len(bad),flush=True)
  write(SP/'robot_visibility_probe.json',dict(plan_sha256=sha(planpath),complete=len(out)==len(plan['records']),rows=out,scope='raw circle candidates only; no identity certification, causal success or closed-loop gain'))
if __name__=='__main__':main()
