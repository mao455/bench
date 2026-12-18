"""Local multiview contact sheets only after a frozen signal ranking exists."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import LAB,read,write,sha
from .state import SP

def main(cid):
 frozen=SP/'blind_rankings'/f'{cid}.json';ranking=read(frozen);card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];dest=SP/'media'/cid;dest.mkdir(parents=True,exist_ok=True)
 groups={'systematic':ranking['unalerted_review_ticks']}
 events=[z['event'] for p in ranking['ranking']['candidates'] for z in p['evidence']]
 groups['alarms']=sorted(set(max(0,int(e[k])+d) for e in events for k in ['first_tick','peak_tick','confirmation_tick'] if e.get(k) is not None for d in [0,10]))
 paths=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  for label,ticks in groups.items():
   ticks=[t for t in ticks if t<len(f['robot/qpos'])]
   for offset in range(0,len(ticks),12):
    selected=ticks[offset:offset+12];sheet=np.zeros((len(selected)*172,642,3),np.uint8)
    for i,t in enumerate(selected):
     for j,cam in enumerate(['cam_overhead','cam_stereo_left','cam_wrist_right']):
      frame=cv2.imdecode(f[f'cameras/{cam}/rgb'][t],cv2.IMREAD_COLOR);frame=cv2.resize(frame,(214,160));cv2.putText(frame,f'{cid} {t} {cam[4:]}',(3,12),cv2.FONT_HERSHEY_SIMPLEX,.32,(0,0,255),1);sheet[i*172:i*172+160,j*214:(j+1)*214]=frame
    p=dest/f'{label}_{offset}.jpg';cv2.imwrite(str(p),sheet);paths.append(dict(file=str(p),ticks=selected))
 write(SP/'blind_rankings'/f'{cid}_frames_prepared.json',dict(ranking_sha256=sha(frozen),files=paths,scope='not itself a human/model visual review'))
 print(paths)
if __name__=='__main__':main(sys.argv[1])
