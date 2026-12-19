"""Named measured hand geometry and next fixed-orientation capture corridor."""
import numpy as np,fcl

def corridor(geometry,q,center,local,radius,margin=.015):
    if center is None:return dict(clear=False,reason='missing_current_sphere')
    poses=geometry.poses(q);P=poses['left_palm_link'];end=P[:3,:3]@np.asarray(local)+P[:3,3];start=np.asarray(center,float);distance=float(np.linalg.norm(end-start));count=max(2,int(np.ceil(distance/.001))+1)
    objects=[]
    for i,name in enumerate(geometry.names):
        if name.startswith('left_'):
            T=poses[name];objects.append((name,fcl.CollisionObject(geometry.models[i],fcl.Transform(T[:3,:3],T[:3,3]))))
    # Additional half-step inflation covers the linear interval between sampled sphere centers.
    expanded=float(radius)+margin+distance/(2*(count-1));sphere=fcl.Sphere(expanded)
    for u in np.linspace(0.,1.,count):
        ball=fcl.CollisionObject(sphere,fcl.Transform(np.eye(3),start+u*(end-start)))
        for name,obj in objects:
            result=fcl.CollisionResult();fcl.collide(obj,ball,fcl.CollisionRequest(num_max_contacts=1),result)
            if result.is_collision:return dict(clear=False,reason='nominal_capture_corridor_blocked',link=name,fraction=float(u),samples=count,margin_m=margin)
    return dict(clear=True,reason='nominal_capture_corridor_clear',samples=count,margin_m=margin,endpoint_m=end.tolist())
