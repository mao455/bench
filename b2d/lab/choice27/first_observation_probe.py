"""Read-only first-ball RGB gate diagnosis from recorded observations."""
import io
import sys
import h5py
import numpy as np
from PIL import Image,ImageDraw
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def inspect(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
 ev=events(run,ep);ds=[e for e in ev if e['skill_event']=='decision'];obs=[e for e in ds if e.get('mode')=='observe']
 firstclear=next((e['tick'] for e in ev if e['skill_event']=='transition' and e.get('next_mode')=='clearance'),None)
 fresh=[e for e in obs if e.get('visible')];consecutive=0;maximum=0
 for e in obs:consecutive=consecutive+1 if e.get('visible') else 0;maximum=max(maximum,consecutive)
 result=dict(card=cid,observe_frames=len(obs),fresh_observe_frames=len(fresh),fresh_first400=sum(e['tick']<400 for e in fresh),longest_consecutive_fresh=maximum,first_clearance=firstclear,first_stale_hypothesis=next((e for e in obs if e.get('center') is not None),None),identity_rejections=[e for e in ev if e['skill_event']=='identity_innovation_rejected'],scope='Actual logged live detection and stage gates. Re-rendered annotations below decode recorded JPEG RGB; they are not bitwise live input replay.')
 path=next((run/'recordings').rglob('*.hdf5'));sys.path.insert(0,str(CANDIDATES/c['option']))
 from vision import orange
 canvas=Image.new('RGB',(1280,1000),'white');draw=ImageDraw.Draw(canvas);rows=[]
 with h5py.File(path) as f:
  ticks=[2,123,298,min(871,len(f['robot/qpos'])-1)]
  for i,t in enumerate(ticks):
   im=Image.open(io.BytesIO(np.asarray(f['cameras/cam_overhead/rgb'][t],np.uint8).tobytes())).convert('RGB');d=orange(np.asarray(im));dr=ImageDraw.Draw(im)
   if d is not None:
    u,v,r=d['pixel'];dr.ellipse((u-r,v-r,u+r,v+r),outline='red',width=3)
   x=(i%2)*640;y=(i//2)*500;canvas.paste(im,(x,y+20));draw.text((x+4,y+4),f'{cid} tick={t}; current detector on recorded JPEG',fill='black')
   rows.append(dict(tick=t,detected=d is not None,center=None if d is None else d['center'].tolist(),pixel=None if d is None else d['pixel']))
 result['recorded_JPEG_detector']=rows;result['recording_sha256']=sha(path)
 canvas.save(SP/f'{cid}_first_observation.jpg');write(SP/f'{cid}_first_observation_probe.json',result)
 print({k:v for k,v in result.items() if k not in ['identity_rejections','first_stale_hypothesis']})


if __name__=='__main__':inspect(sys.argv[1])
