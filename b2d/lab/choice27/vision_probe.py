"""Read-only legal RGB detector diagnostics; no object truth or test-layout inputs to detector."""
import os,sys,io
from pathlib import Path
import numpy as np,h5py
from PIL import Image,ImageDraw
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main(cid):
    sys.path.insert(0,str(PROJECT/'research/work/choice27/B/rep1/frozen_v31'))
    from golf_plane import PlaneGolf
    from golf_vision import circles
    c=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=read(run/f'audit/layout_episode_{ep:06d}.json');G=Geometry();o=PlaneGolf();prior=np.array(read(PROJECT/'research/work/choice27/B/rep1/frozen_v31/capture_prior.json')['held_center_local_m']);out=[];canvas=Image.new('RGB',(1280,1000),'white');draw=ImageDraw.Draw(canvas)
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in range(360,471,5):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right']};q=dict(zip(layout['active_joint_names'],map(float,f['robot/qpos'][tick])));P=G.poses(q)['right_palm_link'];anchor=P[:3,:3]@prior+P[:3,3];d=o.update(tick,rgb,anchor)
            tracks=[dict(center=t['center'],pixel=t['pixel'],radius_m=t['radius_m'],age=tick-t['tick'],history=len(t['history']),consistent=t['consistent'],anchor_distance_m=float(np.linalg.norm(np.asarray(t['center'])[:2]-anchor[:2]))) for t in o.memory.tracks]
            out.append(dict(tick=tick,anchor=anchor.tolist(),plane=None if o.plane is None else o.plane.tolist(),selected=None if d is None else d['center'].tolist(),tracks=sorted(tracks,key=lambda x:x['anchor_distance_m'])[:12]))
            if tick in (370,400,430,460):
                k=[370,400,430,460].index(tick);x=(k%2)*640;y=(k//2)*500;im=Image.fromarray(rgb['cam_overhead']);dr=ImageDraw.Draw(im)
                for pix,_,_,fill in circles(rgb['cam_overhead']):
                    u,v,r=pix;dr.ellipse((u-r,v-r,u+r,v+r),outline='red',width=1)
                canvas.paste(im,(x,y+20));draw.text((x+4,y+4),f'{cid} t={tick}; raw RGB with detector circles',fill='black')
    write(SP/f'{cid}_legal_vision_probe.json',out);canvas.save(SP/f'{cid}_legal_vision_probe.jpg');print([(r['tick'],r['selected'],[(t['pixel'],t['history'],round(t['anchor_distance_m'],3)) for t in r['tracks'][:3]]) for r in out if r['tick'] in (370,400,430,460)])
if __name__=='__main__':main(sys.argv[1])
