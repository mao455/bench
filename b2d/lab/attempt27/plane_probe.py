"""Current legal stereo support estimate; truth only labels its offline error."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write
from .signals import SP,card_source,extract,BR,BT

def main():
 sys.path.insert(0,str(PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r'))
 from stereo_surface import StereoSurface
 out=[]
 for cid,ticks in [('C035',[390,400,405,410,415,420,425,435,540,550,560,570,650,665,675,685]),('C036',[400,420,440,460,470,480])]:
  c,r=card_source(cid);x,m=extract(r,c['episodes'][0]);surface=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for t in ticks:
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);plane=None if surface.last_surface is None else surface.last_surface[-1]
    palm=x['palm'][t,:,:3,3];world=palm@BR.T+BT;true=.75+m['sample']['spatial']['table_height']['height_offset_m'];est=None if plane is None else world[:,:2]@plane[:2]+plane[2]
    row=dict(card=cid,tick=t,plane=None if plane is None else plane.tolist(),height_error_mm=None if est is None else ((est-true)*1000).tolist(),minimum_finger_z_m=x['finger_min'][t,:,2].tolist(),true_support_base_m=true-.75)
    out.append(row);print(row,flush=True)
 write(SP/'current_stereo_plane_probe.json',out)
if __name__=='__main__':main()
