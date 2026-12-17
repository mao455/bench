"""Export original execution frames only; never infer success from montage."""
import sys,cv2,h5py
from b2d.lab.core import *
def frames(run_id,episode,ticks):
 run=LAB/'runs'/run_id;rec=next((run/'recordings').rglob(f'episode_{episode:06d}.hdf5'));imgs=[]
 with h5py.File(rec) as f:
  for t in ticks:
   if t>=len(f['robot/qpos']):continue
   im=cv2.hconcat([cv2.resize(cv2.imdecode(f['cameras/'+cam+'/rgb'][t],1),(320,240)) for cam in ('cam_overhead','cam_wrist_left','cam_wrist_right')]);cv2.putText(im,f'{episode} tick{t} {t/20:.2f}s',(5,20),0,.55,(255,255,255),1);imgs.append(im)
 out=study_path('domain27')/'frames'/f'{run_id}_{episode}.jpg';out.parent.mkdir(exist_ok=True);cv2.imwrite(str(out),cv2.vconcat(imgs))
 append(study_path('domain27')/'frame_index.jsonl',{'run':run_id,'episode':episode,'ticks':ticks,'frame_path':str(out),'source':str(rec),'source_sha256':sha(rec),'kind':'actual execution, not reenactment'})
 return str(out)
if __name__=='__main__':print(frames(sys.argv[1],int(sys.argv[2]),[int(t) for t in sys.argv[3:]]))
