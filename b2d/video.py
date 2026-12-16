"""Render native inference HDF5 camera frames to an annotated four-view MP4."""
import argparse
import io
import json
from pathlib import Path
import h5py
import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw

CAMERAS=['cam_overhead','cam_stereo_left','cam_wrist_left','cam_wrist_right']


def convert(path,output,fps=20):
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():raise FileExistsError(output)
    report={'source':str(path),'mp4':str(output),'fps':fps,'missing_frames':{},'evidence_type':'recorded policy run; success is determined by native metrics'}
    with h5py.File(path,'r') as f:
        cameras={name:f[f'cameras/{name}/rgb'] for name in CAMERAS if f'cameras/{name}/rgb' in f}
        if not cameras:raise ValueError(f'No camera frames: {path}')
        n=max(len(x) for x in cameras.values());report['frames']=n
        report['missing_frames']={name:0 for name in CAMERAS}
        with imageio.get_writer(str(output),fps=fps,codec='libx264',quality=8,macro_block_size=16) as writer:
            for index in range(n):
                canvas=Image.new('RGB',(1280,768));draw=ImageDraw.Draw(canvas)
                for c,name in enumerate(CAMERAS):
                    x=(c%2)*640;y=(c//2)*384
                    dataset=cameras.get(name)
                    blob=b'' if dataset is None or index>=len(dataset) else np.asarray(dataset[index],dtype=np.uint8).tobytes()
                    if blob:
                        frame=Image.open(io.BytesIO(blob)).convert('RGB');frame.thumbnail((640,352));canvas.paste(frame,(x+(640-frame.width)//2,y+24))
                    else:report['missing_frames'][name]+=1
                    draw.text((x+8,y+6),f'{name} | {index/fps:.2f}s'+(' | MISSING' if not blob else ''),fill='white')
                writer.append_data(np.asarray(canvas))
    # Actually decode the resulting stream, rather than merely checking its size.
    reader=imageio.get_reader(str(output));decoded=sum(1 for _ in reader);reader.close()
    if decoded!=report['frames']:raise ValueError('MP4 decode/frame-count mismatch')
    report['decoded_frames']=decoded;report['playable']=True
    output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def convert_directory(source,dest):
    return [convert(p,dest/p.relative_to(source).with_suffix('.mp4')) for p in sorted(source.rglob('*.hdf5'))]


def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--fps',type=float,default=20);a=p.parse_args()
    print(json.dumps(convert(a.source,a.output,a.fps),indent=2))
if __name__=='__main__':main()
