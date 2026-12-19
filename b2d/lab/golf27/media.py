"""Local recorded frames only; bounded clips with policy-tick annotation and decode check."""
import io
import numpy as np,h5py,imageio.v2 as imageio
from PIL import Image,ImageDraw
from b2d.lab.core import *
from .state import SP
CAMS=['cam_overhead','cam_stereo_left','cam_wrist_right','cam_wrist_left']
def frame(f,t,label):
 canvas=Image.new('RGB',(1280,768));d=ImageDraw.Draw(canvas)
 for i,cam in enumerate(CAMS):
  blob=np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes();im=Image.open(io.BytesIO(blob)).convert('RGB');im.thumbnail((640,352));x=(i%2)*640;y=(i//2)*384;canvas.paste(im,(x,y+24));d.text((x+5,y+5),f'{label} | tick {t} | {t/20:.2f}s | {cam}',fill='white')
 return canvas

def build(cid,start=0,end=None):
 c=read(SP/'cards'/f'{cid}.json');src=next((LAB/'runs'/c['run_id']/'recordings').rglob('*.hdf5'));out=SP/'videos'/f'{cid}_{start}_{end or "full"}.mp4';out.parent.mkdir(exist_ok=True)
 if out.exists():return str(out)
 with h5py.File(src) as f:
  end=min(end or len(f['robot/qpos']),len(f['robot/qpos']))
  with imageio.get_writer(str(out),fps=20,codec='libx264',quality=7,ffmpeg_params=['-threads','1']) as writer:
   for t in range(start,end):writer.append_data(np.asarray(frame(f,t,cid)))
 with imageio.get_reader(str(out)) as reader:decoded=sum(1 for _ in reader)
 assert decoded==end-start
 write(out.with_suffix('.json'),dict(card=cid,source=str(src.relative_to(PROJECT)),source_sha256=sha(src),video_sha256=sha(out),start=start,end_exclusive=end,decoded_frames=decoded,playable=True,no_resimulation=True))
 return str(out)
if __name__=='__main__':
 import sys
 cid=sys.argv[1];start=int(sys.argv[2]) if len(sys.argv)>2 else 0;end=int(sys.argv[3]) if len(sys.argv)>3 else None;print(build(cid,start,end))
