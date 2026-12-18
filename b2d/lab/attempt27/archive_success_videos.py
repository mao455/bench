"""Export missing original strict-success footage into the new study only."""
import cv2,h5py
from b2d.lab.core import LAB,read,write,sha
from b2d.video import convert
from .state import SP

def main():
 original={(r['run'],r['layout']):r for r in read(SP/'all_scan_radii_corrected.json')};views=read(SP/'segment_viewer_inventory.json')['rows'];missing=[r for r in views if not r['video_available'] and original[(r['run'],r['episode'])].get('strict')=='pass'];dest=SP/'archive_videos';dest.mkdir(exist_ok=True);out=[]
 for r in missing:
  run=LAB/'runs'/r['run'];ep=r['episode'];source=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));target=dest/f'{r["run"]}_{ep}.mp4'
  if not target.exists():convert(source,target)
  cap=cv2.VideoCapture(str(target));count=0
  while cap.read()[0]:count+=1
  cap.release()
  with h5py.File(source) as f:expected=len(f['robot/qpos'])
  assert count==expected,(source,count,expected)
  out.append(dict(run=r['run'],episode=ep,file=str(target.relative_to(SP)),decoded_frames=count,source_sha256=sha(source),video_sha256=sha(target),old_research_unchanged=True));write(dest/'index.json',out);print(r['run'],ep,count,flush=True)
if __name__=='__main__':main()
