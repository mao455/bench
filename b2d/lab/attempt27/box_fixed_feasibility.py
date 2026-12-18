"""Offline nominal routes to the original box; no counterfactual simulation.
Measured object centers are explicitly offline geometry inputs, never policy inputs.
"""
import sys,time,json,numpy as np
from b2d.lab.core import PROJECT,read,write
from b2d.lab.reach27.geometry import Geometry,events,URDF
from b2d.control import JointLayout
from .signals import SP,card_source,extract

def main():
 path=PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r';sys.path.insert(0,str(path))
 from robot import Robot
 from sphere_route import plan as transport
 from approach_feasibility import plan as approach
 c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=events(r,c['episodes'][0]);B=np.array(next(e['center'] for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis'));held=np.array(next(e['local_center_m'] for e in ev if e['skill_event']=='tennis_trial_lift_observed'));prior=read(path/'tennis_prior.json');robot=Robot(URDF);g=Geometry();rows=[]
 for t in [800,957]:
  q=x['q'][t];P=robot.pose(dict(zip(layout.names,map(float,q))),'left_palm_link');open_hand=dict(prior['open_hand']);open_hand['left_finger1_joint1']=float(layout.initial_target[layout.names.index('left_finger1_joint1')]);start=time.monotonic();out=approach(robot,g,layout,q,x['C'][t,3],P[:3,:3],np.array(prior['held_center_local_m']),open_hand,1190-t);rows.append(dict(kind='pregrasp',tick=t,source='offline actual object center; observation feasibility unproven',result=out,seconds=time.monotonic()-start));print('approach',t,out['viable'],out['transport_slack_ticks'],flush=True)
 for t in [1030,1046]:
  start=time.monotonic();route,report=transport(robot,g,layout,x['q'][t],x['a'][t-1],held,B,prior['radius_m'],1190-t);rows.append(dict(kind='fixed_initial_box_transport',tick=t,box_initial_legal_anchor_m=B.tolist(),result=report,waypoints=None if route is None else [q.tolist() for q in route['waypoints']],seconds=time.monotonic()-start));print('transport',t,report.get('found'),report.get('reason'),flush=True);write(SP/'C035_fixed_box_feasibility.json',dict(rows=rows,scope='nominal finite geometry only; starts use actual later hand states after original box motion, so this does not establish a dynamically reachable no-box-movement trajectory; no original target prescribed box movement'))
if __name__=='__main__':main()
