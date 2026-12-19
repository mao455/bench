"""Corrected whole-mesh search: explicit collision must precede BVH distance."""
import sys,itertools,time
import numpy as np,fcl,trimesh
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main():
    parent=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(parent));from robot import Robot
    G=Geometry();robot=Robot(URDF);card=read(SP/'cards/G021.json');run=LAB/'runs'/card['run_id'];layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');names=layout['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']));prior=read(PROJECT/'research/work/reach27/B/rep1/golf_goalset_v6/golf_prior.json');lower=dict(zip(names,layout['lower']));upper=dict(zip(names,layout['upper']));radius=.021;inner=radius-.001;request=fcl.DistanceRequest(enable_nearest_points=True);sphere=fcl.CollisionObject(fcl.Sphere(inner));results=[]
    indices=[i for i,n in enumerate(G.names) if n.startswith(('right_finger','right_palm'))]
    normals=[]
    for k in range(512):
        z=1-2*(k+.5)/512;angle=k*np.pi*(3-np.sqrt(5));normals.append([np.sqrt(1-z*z)*np.cos(angle),np.sqrt(1-z*z)*np.sin(angle),z])
    normals=np.array(normals);original=np.array(prior['orientation']);normals=normals[normals@original[2,:]>=0]
    for style,blend in itertools.product(['interior','folded_distal'],[.25,.5,.75,1.]):
        named=base.copy();hand={}
        for name in prior['closed_hand']:
            value=(1-blend)*prior['open_hand'][name]+blend*prior['closed_hand'][name];hand[name]=float(np.clip(value,lower[name]+.08,upper[name]-.08))
        if style=='folded_distal':
            for k in range(2,6):hand[f'right_finger{k}_joint3']=.6;hand[f'right_finger{k}_joint4']=.5
        named.update(hand);opened=named.copy()
        for k in range(1,6):
            name=f'right_finger{k}_joint1';opened[name]=max(lower[name]+.08,named[name]-.25)
        objects={};clouds=[];P=robot.pose(named);inverse=np.linalg.inv(P)
        for phase,values in [('closed',named),('open',opened)]:
            poses=G.poses(values);objects[phase]=[];points=[]
            for i in indices:
                name=G.names[i];T=inverse@poses[name];objects[phase].append((name,fcl.CollisionObject(G.models[i],fcl.Transform(T[:3,:3],T[:3,3]))));points.append(G.meshes[i][0]@T[:3,:3].T+T[:3,3])
            clouds.append(np.concatenate(points))
        cloud=np.concatenate(clouds);hull=cloud[ConvexHull(cloud).vertices];support=(hull@normals.T).min(0);lo=clouds[0].min(0);hi=clouds[0].max(0);axes=[np.arange(lo[j],hi[j]+.003,.006) for j in range(3)];count=0;opposed=0;open_clear=0;plans=[];begin=time.monotonic()
        for xyz in itertools.product(*axes):
            C=np.array(xyz);margins=support-normals@C+radius;best=int(np.argmax(margins))
            if margins[best]<.002:continue
            count+=1;sphere.setTransform(fcl.Transform(np.eye(3),C));contacts=[];collision=False
            for name,obj in objects['closed']:
                overlap=fcl.CollisionResult();fcl.collide(sphere,obj,fcl.CollisionRequest(),overlap)
                if overlap.is_collision:collision=True;break
                result=fcl.DistanceResult();distance=fcl.distance(sphere,obj,request,result)
                if not np.isfinite(distance) or distance<0:collision=True;break
                if distance<=.005:
                    direction=np.array(result.nearest_points[1])-C;length=np.linalg.norm(direction)
                    if length>1e-6:contacts.append((0 if name.startswith('right_palm') else int(name.split('finger')[1][0]),direction/length,float(distance),name))
            if collision or not any(a[0]!=b[0] and a[1]@b[1]<-.5 for a,b in itertools.combinations(contacts,2)):continue
            opposed+=1
            for name,obj in objects['open']:
                overlap=fcl.CollisionResult();fcl.collide(sphere,obj,fcl.CollisionRequest(),overlap)
                if overlap.is_collision:collision=True;break
                result=fcl.DistanceResult();distance=fcl.distance(sphere,obj,request,result)
                if not np.isfinite(distance) or distance<.003:collision=True;break
            if collision:continue
            open_clear+=1;n=normals[best];rotation,_=Rotation.align_vectors([n],[original[2,:]]);R=original@rotation.as_matrix().T
            plans.append(dict(center_local_m=C.tolist(),radius_m=radius,open_hand={k:float(opened[k]) for k in hand},closed_hand=hand,orientation=R.tolist(),nominal_table_clearance_m=float(margins[best]),contact_links=[v[3] for v in contacts],inner_sphere_gaps_m=[v[2] for v in contacts],robust10mm_geometry=bool(margins[best]>=.010)))
        plans.sort(key=lambda p:-p['nominal_table_clearance_m']);row=dict(style=style,blend=blend,clearance_screen_candidates=count,opposed_candidates=opposed,open_clear_candidates=open_clear,plans=plans[:30],elapsed_s=time.monotonic()-begin);results.append(row);print(style,blend,count,opposed,open_clear,'best_mm',None if not plans else round(plans[0]['nominal_table_clearance_m']*1000,1),'seconds',round(row['elapsed_s'],1),flush=True)
    write(SP/'mesh_grasp_v2_probe.json',dict(rows=results,simulation_calls=0,truth_used=False,scope='finite6mm cavity grid, explicit inner-sphere collision and whole-link mesh distances; nominal two-sided contact and open/closed table clearance, not verified force closure, swept approach, IK or grasp dynamics',input_prior='historical legal RGB/command prior and nominal robot geometry only'))

if __name__=='__main__':main()
