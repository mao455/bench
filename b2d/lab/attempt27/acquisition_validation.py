"""Screen broad initial re-acquisition across every nominated old/new record.
Truth labels are isolated after the legal detector and shared admission function.
"""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import read,write,LAB,PROJECT,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .acquisition import AcquisitionRecovery
from .signals import extract

def main():
 sys.path.insert(0,str(CANDIDATES/'support_source_v1'));from vision import orange
 source=read(SP/'initial_acquisition_stall_scan.json');plan=SP/'initial_acquisition_validation_plan.json'
 if not plan.exists():write(plan,dict(records=source['records'],source_sha256=sha(SP/'initial_acquisition_stall_scan.json'),controller_sha256=sha(PROJECT/'b2d/lab/attempt27/acquisition.py'),design_layouts=[1896,1898],window_ticks=30,selection='every event nominated by physical-stall and initial-acquisition scan; no success filtering',acceptance_label='separately show15/30/50mm geometric errors, no claimed guaranteed identity'))
 rows=[]
 for record in read(plan)['records']:
  r=LAB/'runs'/record['run'];ep=record['layout'];e=record['events'][0];last=e['last_visible_tick']+1;start=e['last_visible_tick']+11;model=AcquisitionRecovery();accepted=None;history=[]
  with h5py.File(next((r/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:
   for tick in range(start,min(start+30,len(f['robot/qpos']))):
    rgb=cv2.cvtColor(cv2.imdecode(f['cameras/cam_overhead/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB);proposal=orange(rgb,None,None);picked,report=model.step('observe',tick+1,last,e['center'],1190-tick,proposal);history.append(dict(tick=tick,report=report))
    if picked is not None:accepted=dict(tick=tick,center=np.asarray(picked['center']).tolist());break
  row=dict(run=r.name,layout=ep,start_tick=start,accepted=accepted,history=history,design_layout=ep in [1896,1898])
  if accepted:
   x,m=extract(r,ep);err=float(np.linalg.norm(np.asarray(accepted['center'])-x['C'][accepted['tick'],0]));row['offline_truth_error_mm']=1000*err;row['old_hypothesis_error_mm']=1000*float(np.linalg.norm(np.asarray(e['center'])-x['C'][start,0]))
  rows.append(row);write(SP/'initial_acquisition_validation.json',dict(rows=rows,scope='JPEG broad-detector historical screen; no rollout, contact or independent identity proof'));print(ep,accepted is not None,row.get('offline_truth_error_mm'),flush=True)
if __name__=='__main__':main()
