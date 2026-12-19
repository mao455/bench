"""Offline open-hand approach geometry, with explicitly perturbed ball centers.

Uses nominal robot/grasp priors only. No contact-force or dynamics inference.
This probe neither edits a candidate nor allocates a simulation.
"""
import sys,itertools
import numpy as np
import fcl
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP


def pair_gap(obj,ball):
    collision=fcl.CollisionResult()
    fcl.collide(obj,ball,fcl.CollisionRequest(),collision)
    if collision.is_collision:return -1.
    return float(fcl.distance(obj,ball,fcl.DistanceRequest(),fcl.DistanceResult()))


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'
    sys.path.insert(0,str(root))
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1'))
    from mesh_contact import local_meshes
    from robot import Robot
    grasp_path=PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1/mesh_nominal_grasps.json'
    grasp=read(grasp_path)['plans'][0];robot=Robot(URDF);geometry=Geometry()
    c=read(SP/'cards/G038.json');run=LAB/'runs'/c['run_id']
    layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')
    named=dict(zip(layout['active_joint_names'],lines(run/'audit/attempt27_layers.jsonl')[0]['q']))
    named.update(grasp['open_hand']);meshes=local_meshes(geometry,robot,named)
    objects=[]
    for name,vertices,faces in meshes:
        model=fcl.BVHModel();model.beginModel(len(vertices),len(faces));model.addSubModel(vertices,faces);model.endModel()
        objects.append((name,fcl.CollisionObject(model),vertices))
    C=np.array(grasp['center_local_m']);R=np.array(grasp['orientation']);radius=grasp['radius_m']
    offsets=np.array(list(itertools.product([-.010,0.,.010],repeat=3)))
    paths=[('vertical',np.array([0.,0.,1.]))]
    for x,y in [(1,0),(-1,0),(0,1),(0,-1)]:
        for z in [.3,1.]:
            direction=np.array([x,y,z]);direction/=np.linalg.norm(direction)
            paths.append((f'oblique_{x}_{y}_{z}',direction))
    rows=[]
    for label,direction in paths:
        gaps=[];table=[];first=None
        for distance in np.linspace(.16,0.,33):
            displacement=distance*direction
            table.append(min(float(np.min(((v-C)@R.T+displacement)[:,2])+radius) for _,_,v in objects))
            center_results=[]
            for offset in offsets:
                center=C+R.T@(offset-displacement)
                ball=fcl.CollisionObject(fcl.Sphere(radius),fcl.Transform(np.eye(3),center))
                best=(float('inf'),None)
                for name,obj,_ in objects:
                    value=pair_gap(obj,ball)
                    if value<best[0]:best=(float(value),name)
                center_results.append(best[0])
                if np.all(offset==0) and best[0]<0 and first is None:first=dict(distance_to_endpoint_m=float(distance),link=best[1])
            gaps.append(center_results)
        gaps=np.asarray(gaps)
        row=dict(method=label,approach_from_direction=direction.tolist(),nominal_collision=bool(np.any(gaps[:,13]<0)),first_nominal_overlap=first,nominal_min_gap_m=float(gaps[:,13].min()),minimum_table_gap_m=min(table),clear_perturbed_positions=int(np.sum(np.all(gaps>=0,axis=0))),perturbed_positions=len(offsets),offsets_table_m=offsets.tolist(),minimum_gap_by_offset_m=gaps.min(0).tolist())
        rows.append(row);print({k:v for k,v in row.items() if k not in ['offsets_table_m','minimum_gap_by_offset_m']},flush=True)
    write(SP/'open_sweep_probe_v2.json',dict(rows=rows,grasp_sha256=sha(grasp_path),simulation_calls=0,supersedes='open_sweep_probe.json used unsigned FCL distance alone; its zero-distance collision classifications are invalid',scope='explicit BVH/sphere collision queries and nominal open-hand meshes; negative value is an overlap sentinel, not penetration depth or measured contact; error-grid count is not a success probability'))

if __name__=='__main__':main()
