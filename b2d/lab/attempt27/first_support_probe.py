"""Offline compare competing first-ball observations to legal registered support."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,read,write
from b2d.lab.reach27.geometry import Geometry,events,URDF
from b2d.control import Obs
from .signals import SP,card_source,extract,BR,BT
from .support_consensus import register_consensus

def main():
 path=PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r';sys.path.insert(0,str(path));from robot import Robot
 from vision import multiview,wrist_ball,world
 from stereo_surface import StereoSurface,ORIGIN
 robot=Robot(URDF);G=Geometry();cal=read(path/'calibration.json');radius=read(path/'prior.json')['physical_radius_prior_m'];out=[]
 specs=[('A012','attempt27',[100,130,140,150,200,238,350,600,950]),('A011','attempt27',[100,130,140,150]),('C035','choice27',[100,130,140]),('C069','choice27',[100,120,130,140])]
 for cid,study,ticks in specs:
  c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);ev=events(r,c['episodes'][0]);dec={e['tick']:e for e in ev if e['skill_event']=='decision'};surface=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for t in ticks:
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in f['cameras']};obs=Obs(q=x['q'][t],rgb=rgb,instruction='');q=dict(zip(m['names'],map(float,obs.q)));previous=dec.get(t-1,{}).get('center');previous=None if previous is None else np.asarray(previous);tri=multiview(obs,q,robot,cal,previous);detections=[]
    if tri is not None:detections.append(tri)
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
     cc=cal[side];T=robot.pose(q,link)@np.array(cc['mount']);wd=wrist_ball(rgb['cam_wrist_'+side],T,np.array(cc['K']),np.array(cc['dist']),radius,previous)
     if wd is not None:wd['source']='fresh_'+side+'_wrist';detections.append(wd)
    surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);reg=dict(available=False) if surface.last_surface is None else register_consensus(G,m['names'],obs.q,surface.last_surface,BR,BT,ORIGIN);rows=[]
    for d in detections:
     center=np.asarray(d['center']);w=world(center);res=None if not reg.get('available') else float(w[2]-reg['plane_corrected'][2]-radius)
     rows.append(dict(source=d['source'],center=center.tolist(),support_residual_m=res,source_uncertainty=d.get('uncertainty'),independent_error_offline_mm=float(np.linalg.norm(center-x['C'][t,0])*1000)))
    o=dict(card=cid,tick=t,phase=dec.get(t,{}).get('mode'),registration=reg,sources=rows);out.append(o);print(cid,t,reg.get('available'),[(d['source'],None if d['support_residual_m'] is None else round(1000*d['support_residual_m'],2),round(d['independent_error_offline_mm'],2)) for d in rows],flush=True)
 write(SP/'first_support_source_probe.json',dict(rows=out,scope='legal source estimates and current robot/stereo support; actual ball center used only for independent error labels after estimation. Support hypothesis cannot certify airborne or displaced objects.'))
if __name__=='__main__':main()
