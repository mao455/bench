"""Nominal mesh contact checks, independent of FCL's colliding-distance output.

A distance call alone cannot certify that a sphere and a BVH do not intersect.
Use explicit collision queries and independently find closest triangle points.
No measured force, simulator state or target truth is accepted here.
"""
import itertools
import numpy as np
import fcl
import trimesh


def sphere_link(vertices, faces, center, radius, inner_allowance=.001):
    vertices=np.asarray(vertices,float);faces=np.asarray(faces,int);center=np.asarray(center,float)
    mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
    nearest,distance,_=trimesh.proximity.closest_point_naive(mesh,center[None,:])
    distance=float(distance[0]);normal=(nearest[0]-center)/max(distance,1e-12)
    model=fcl.BVHModel();model.beginModel(len(vertices),len(faces));model.addSubModel(vertices,faces.astype(np.int32));model.endModel()
    result=fcl.CollisionResult();fcl.collide(fcl.CollisionObject(fcl.Sphere(radius-inner_allowance),fcl.Transform(np.eye(3),center)),fcl.CollisionObject(model),fcl.CollisionRequest(),result)
    # Solid-containment ambiguity cannot be treated as safe. This is uncommon for
    # finger shells, but a closed link entirely surrounding the center is unsafe.
    contained=None
    if mesh.is_watertight:
        try:contained=bool(mesh.contains(center[None,:])[0])
        except (ImportError,ModuleNotFoundError):pass
    return dict(inner_collision=bool(result.is_collision or distance<radius-inner_allowance-1e-9 or contained is True),surface_gap_m=distance-radius,normal_local=normal.tolist(),distance_from_center_m=distance,watertight=bool(mesh.is_watertight),center_contained=contained)


def local_meshes(geometry,robot,named,side='right'):
    palm=robot.pose(named,f'{side}_palm_link');inverse=np.linalg.inv(palm);poses=geometry.poses(named);out=[]
    for i,name in enumerate(geometry.names):
        if not name.startswith((f'{side}_finger',f'{side}_palm')):continue
        T=inverse@poses[name];vertices,faces=geometry.meshes[i]
        out.append((name,vertices@T[:3,:3].T+T[:3,3],faces))
    return out


def internal_intersections(geometry,meshes):
    objects={};collisions=[]
    for name,vertices,faces in meshes:
        model=fcl.BVHModel();model.beginModel(len(vertices),len(faces));model.addSubModel(vertices,np.asarray(faces,np.int32));model.endModel();objects[name]=fcl.CollisionObject(model)
    for a,b in itertools.combinations(objects,2):
        ca,cb=geometry.components[a],geometry.components[b]
        if ca==cb or frozenset((ca,cb)) in geometry.adjacent:continue
        result=fcl.CollisionResult();fcl.collide(objects[a],objects[b],fcl.CollisionRequest(),result)
        if result.is_collision:collisions.append([a,b])
    return collisions


def audit_pose(geometry,robot,named,plan):
    meshes=local_meshes(geometry,robot,named);center=np.array(plan['center_local_m']);radius=plan['radius_m'];R=np.array(plan['orientation']);contacts=[];penetrations=[]
    table_gap=min(float(np.min(((vertices-center)@R.T)[:,2])+radius) for _,vertices,_ in meshes)
    for name,vertices,faces in meshes:
        value=sphere_link(vertices,faces,center,radius)
        value['link']=name
        if value['inner_collision']:penetrations.append(value)
        if -.001-1e-9<=value['surface_gap_m']<=.005:contacts.append(value)
    return dict(table_clearance_m=table_gap,contacts=contacts,inner_penetrations=penetrations,internal_intersections=internal_intersections(geometry,meshes))
