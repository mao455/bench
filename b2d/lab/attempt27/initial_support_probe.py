"""Frozen offline startup screen of raised orange stereo evidence; truth labels last."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from .state import SP,CANDIDATES
from .signals import extract

def main():
 path=CANDIDATES/'support_source_v1';sys.path.insert(0,str(path));from stereo_surface import StereoSurface
 radius=read(path/'prior.json')['physical_radius_prior_m'];planpath=SP/'initial_support_validation_plan.json'
 if not planpath.exists():
  cards={c['id']:c for c in lines(SP/'experiments.jsonl')};ids=[i for b in read(SP/'S009_locked_blocks.json')['blocks'] for i in b]+['A029','A034'];records=[dict(card=i,run=cards[i]['run_id'],episode=cards[i]['episodes'][0]) for i in ids]
  write(planpath,dict(records=records,ticks=[1,3,5,10,20,29],radius=radius,detector_sha256=sha(path/'stereo_surface.py'),admission='unchanged current stereo elevated orange component detector; no controller change',label_thresholds_mm=[15,30,50],known_design_cases=['A035','A029','A034'],scope='all20locked qualification layouts plus2previous identity counterexamples; not blind and not dynamical counterfactual'))
 plan=read(planpath);assert plan['detector_sha256']==sha(path/'stereo_surface.py');rows=[]
 for spec in plan['records']:
  r=LAB/'runs'/spec['run'];ep=spec['episode'];x,m=extract(r,ep);detector=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for tick in plan['ticks']:
    rgb={side:cv2.cvtColor(cv2.imdecode(f[f'cameras/cam_stereo_{side}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for side in ['left','right']}
    proposal,report=detector.detect(rgb['left'],rgb['right'],radius=radius)
    row=dict(**spec,tick=tick,available=proposal is not None,components=len(report.get('candidates',[])),reason=report.get('reason'))
    if proposal is not None:
     row.update(center=proposal['center'].tolist(),source=proposal['source'],uncertainty_m=proposal['uncertainty'],height_above_nominal_support_m=proposal['above_support_m'],error_mm_offline_label=1000*float(np.linalg.norm(proposal['center']-x['C'][tick,0])))
    rows.append(row)
  selected=[v for v in rows if v['run']==r.name];print(spec['card'],[(v['tick'],None if not v['available'] else round(v['error_mm_offline_label'],1)) for v in selected],flush=True)
  write(SP/'initial_support_validation.json',dict(plan_sha256=sha(planpath),rows=rows,complete=len(rows)==len(plan['records'])*len(plan['ticks']),scope='isolated offline truth labels; current stereo detector can reject itself; unknown not counted as safe detection'))
 present=[r for r in rows if r['available']];print('SUMMARY',dict(records=len(plan['records']),frames=len(rows),available=len(present),over50mm=sum(r['error_mm_offline_label']>50 for r in present)))
if __name__=='__main__':main()
