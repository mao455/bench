"""Offline ambiguity check: a small-circle hypothesis inside a larger silhouette."""
import io,sys
import cv2,h5py,numpy as np
from PIL import Image
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);samples=[e for e in ev if e['skill_event']=='choice27_independent_command' and e['phase'] in ['preshape_observe','align']][::5];source=next((run/'recordings').rglob('*.hdf5'));rows=[];R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);F=640*15/20.955
 with h5py.File(source) as f:
  for e in samples:
   t=e['tick'];C=np.asarray(e['sphere_m']);W=R@C+T;depth=1.8-W[2];pixel=np.array([320+F*W[0]/depth,240-F*W[1]/depth]);radius=F*.021/depth;im=np.asarray(Image.open(io.BytesIO(np.asarray(f['cameras/cam_overhead/rgb'][t],np.uint8).tobytes())).convert('RGB'));gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);large=cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1),cv2.HOUGH_GRADIENT,1.2,12,param1=90,param2=18,minRadius=max(4,int(np.ceil(2*radius))),maxRadius=65);containing=[]
   if large is not None:
    for u,v,r in large[0]:
     d=float(np.linalg.norm(pixel-[u,v]));margin=float(r-d-radius/2)
     if r>=2*radius and margin>0:containing.append(dict(pixel=[float(u),float(v),float(r)],containment_margin_px=margin,radius_ratio=float(r/radius)))
   rows.append(dict(tick=t,model_source_age=e['observation_age_ticks'],pixel=pixel.tolist(),expected_radius_px=float(radius),larger_containing_silhouettes=containing,ambiguous=bool(containing)))
 result=dict(card=cid,rows=rows,source_sha256=sha(source),scope='Diagnostic only. Current archivedRGB larger Hough silhouettes with existing90/18detectorparameters, legal model projection/21mm radius.2xradius andhalf-small-radius containment are geometric ambiguity hypotheses, not fitted class labels; occluded/overlapping objects can also trigger. No native labels used; no controller changed.')
 write(SP/f'{cid}_outer_silhouette_probe.json',result);print(cid,'ambiguous',sum(x['ambiguous'] for x in rows),'/',len(rows),'first',[x for x in rows if x['ambiguous']][:1],flush=True)


if __name__=='__main__':
 for cid in sys.argv[1:]:probe(cid)
