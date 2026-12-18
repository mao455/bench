"""Cheap legal detector counterfactual; truth scores are appended after predictions."""
import io,sys
import numpy as np,h5py,cv2
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def small_circles(image,original):
 out=original(image);gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
 candidates=cv2.HoughCircles(cv2.GaussianBlur(gray,(3,3),.7),cv2.HOUGH_GRADIENT,1,8,param1=70,param2=10,minRadius=5,maxRadius=15)
 if candidates is None:return out
 for u,v,r in candidates[0]:
  if any(np.linalg.norm(np.array([u,v])-np.array(x[0][:2]))<3 for x in out):continue
  x0=max(0,int(u-r));x1=min(image.shape[1],int(u+r+1));y0=max(0,int(v-r));y1=min(image.shape[0],int(v+r+1));yy,xx=np.ogrid[y0:y1,x0:x1];inside=(xx-u)**2+(yy-v)**2<(.65*r)**2;patch=hsv[y0:y1,x0:x1]
  if not inside.any():continue
  whiteness=float(np.mean(((patch[:,:,1]<100)&(patch[:,:,2]>100))[inside]))
  if whiteness<.8:continue
  out.append(([float(u),float(v),float(r)],np.array([0,0,-1]),0.,.8))
 return out

def main(cid):
 candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31';sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));import golf_plane
 from golf_vision import circles
 from success.state_utils import quat_rotate_vector
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];G=Geometry();prior=np.array(read(candidate/'capture_prior.json')['held_center_local_m']);original=golf_plane.PlaneGolf();alternative=golf_plane.PlaneGolf();rows=[];path=next((run/'recordings').rglob('*.hdf5'));R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(path) as f:
  for tick in range(400,455,5):
   rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right']};q=dict(zip(names,map(float,f['robot/qpos'][tick])));P=G.poses(q)['right_palm_link'];anchor=P[:3,:3]@prior+P[:3,3]
   golf_plane.circles=circles;a=original.update(tick,rgb,anchor);golf_plane.circles=lambda im:small_circles(im,circles);b=alternative.update(tick,rgb,anchor);golf_plane.circles=circles
   C=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-T)
   def pack(d):return None if d is None else dict(center_m=np.asarray(d['center']).tolist(),error_mm=float(np.linalg.norm(d['center']-C)*1000),pixel=d['pixel'],age_ticks=d['age_ticks'])
   rows.append(dict(tick=tick,original=pack(a),alternative=pack(b)))
 summary={}
 for k in ['original','alternative']:
  ds=[r[k] for r in rows if r[k] is not None];summary[k]=dict(assigned_frames=len(rows),available=len(ds),errors_mm=[round(d['error_mm'],3) for d in ds])
 write(SP/f'{cid}_small_circle_probe.json',dict(summary=summary,rows=rows,source_sha256=sha(path),scope='diagnostic only: Hough candidate generation at known small-radius range; same geometry/memory. Truth not available to detector. This is not a registered physical intervention.'))
 print(cid,summary)
if __name__=='__main__':main(sys.argv[1])
