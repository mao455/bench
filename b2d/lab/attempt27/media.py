"""Local-only excerpts and playback verification; no uploads or new simulation."""
import subprocess,html,json
from pathlib import Path
import cv2,imageio_ffmpeg,imageio.v2 as imageio
from b2d.lab.core import LAB,sha,write
from .signals import SP

def build():
 root=SP/'media';root.mkdir(exist_ok=True);source=LAB/'studies/choice27/videos/C035_1830_distal_preshape_v8r.mp4';ff=imageio_ffmpeg.get_ffmpeg_exe();rows=[]
 for label,start,end in [('first_ball',0,380),('soccer',520,805),('box',790,965)]:
  dest=root/f'C035_{label}_{start}_{end}.mp4'
  text=f'C035 | tick %{{eif:n+{start}:d}} | command physics %{{eif:3*(n+{start}):d}}..%{{eif:3*(n+{start})+2:d}}'
  filt=f'trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS,drawtext=text=\'{text}\':x=12:y=12:fontsize=23:fontcolor=white:box=1:boxcolor=black@0.65'
  if not dest.exists() or dest.stat().st_size==0:
   reader=cv2.VideoCapture(str(source));reader.set(cv2.CAP_PROP_POS_FRAMES,start)
   with imageio.get_writer(str(dest),fps=20,codec='libx264',quality=8,macro_block_size=1,ffmpeg_params=['-movflags','+faststart']) as writer:
    for t in range(start,end):
     ok,frame=reader.read()
     if not ok:raise RuntimeError('Original frame missing')
     cv2.rectangle(frame,(0,0),(frame.shape[1],48),(0,0,0),-1)
     cv2.putText(frame,f'C035 | tick {t} | q after physics {3*t-1} | next command {3*t}..{3*t+2}',(10,32),cv2.FONT_HERSHEY_SIMPLEX,.75,(255,255,255),2)
     writer.append_data(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
   reader.release()
  cap=cv2.VideoCapture(str(dest));decoded=0
  while cap.read()[0]:decoded+=1
  cap.release();assert decoded==end-start,(dest,decoded)
  rows.append(dict(file=dest.name,frames=decoded,window=[start,end],sha256=sha(dest),playable=True))
 original=cv2.VideoCapture(str(source));count=0
 while original.read()[0]:count+=1
 original.release();assert count==1092
 write(root/'playback_verification.json',dict(original=str(source),original_sha256=sha(source),original_decoded_frames=count,clips=rows,source='original executed recording, no resimulation',camera_exposure_timestamps='unknown'))
 parts=['<!doctype html><meta charset="utf-8"><title>attempt27 本机证据</title><style>body{max-width:1200px;margin:auto;font:16px sans-serif}video,img{max-width:100%}</style><h1>C035 原始执行与分段</h1><p>录像第t帧：发令前状态，q对应物理步3t−1；随后命令覆盖3t到3t+2。相机曝光时间未记录。已验证完整解码。</p><h2>原片</h2><video controls src="../../choice27/videos/C035_1830_distal_preshape_v8r.mp4"></video>']
 for r in rows:parts.append(f'<h2>{html.escape(r["file"])}</h2><video controls src="{r["file"]}"></video>')
 for name in ['C035_soccer_timeline.png','C035_box_timeline.png']:parts.append(f'<img src="{name}">')
 (root/'index.html').write_text('\n'.join(parts));print('playable',count,[(r['file'],r['frames']) for r in rows])
if __name__=='__main__':build()
