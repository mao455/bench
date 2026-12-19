"""Separate an invariant proximal housing envelope from moving upper-arm surfaces.

The cylinder encloses a connected nominal mesh component around the joint axis.
Its height bound is analytic, not fitted to episode labels or chosen gap values.
Only a positive nominal envelope clearance is admitted; observational uncertainty
and physical contact forces are not certified by this geometry calculation.
"""
import numpy as np
import trimesh
from table_domain import support_gap


def cylinder_lower_z(origin_z,axis_z,axial_min,axial_max,radius):
    return float(origin_z+min(axis_z*axial_min,axis_z*axial_max)-radius*np.sqrt(max(0.,1-axis_z*axis_z)))

class UpperArmSupport:
    def __init__(self,geometry):
        self.geometry=geometry;self.link='upper_arm_link';self.index=geometry.names.index(self.link);joint=next(j for j in geometry.joints if j[1]==self.link);self.axis=np.array(joint[-1],float);self.axis/=np.linalg.norm(self.axis);vertices,faces=geometry.meshes[self.index];parts=trimesh.Trimesh(vertices,faces,process=True).split(only_watertight=False);candidates=[]
        u=np.cross(self.axis,[1.,0,0])
        if np.linalg.norm(u)<.1:u=np.cross(self.axis,[0.,1,0])
        u/=np.linalg.norm(u);v=np.cross(self.axis,u)
        for index,part in enumerate(parts):
            xyz=np.asarray(part.vertices);axial=xyz@self.axis;radial=xyz-np.outer(axial,self.axis);r=np.linalg.norm(radial,axis=1);angles=np.arctan2(radial@v,radial@u);coverage=len(set(np.floor((angles+np.pi)/(2*np.pi)*16).astype(int)%16))/16
            if coverage>=.75 and r.min()>0 and r.max()/r.min()<1.6 and np.ptp(axial)>.005:candidates.append((float(r.max()),index,float(axial.min()),float(axial.max()),coverage))
        if not candidates:raise ValueError('No independently bounded proximal component')
        radius,index,low,high,coverage=min(candidates);self.radius=radius+1e-7;self.axial_min=low;self.axial_max=high;self.selected=index;self.parts=parts;self.component=parts[index];others=[p for i,p in enumerate(parts) if i!=index];self.remaining=trimesh.util.concatenate(others);zero={n:0. for n in geometry.required};P=geometry.poses(zero)[self.link];self.origin_z=float(P[2,3]);self.axis_z=float((P[:3,:3]@self.axis)[2])
        if abs(self.axis_z)>1e-6:raise ValueError('Housing axis is not horizontal in this robot model')
        self.description=dict(component_count=len(parts),selected_component=index,component_vertices=len(self.component.vertices),cylinder_radius_m=self.radius,axial_interval_m=[low,high],angular_coverage=coverage,rule='smallest connected full-angular near-axis component; nominal enclosing cylinder, not measured contact')
    def evaluate(self,poses,table_z):
        P=poses[self.link];axis=P[:3,:3]@self.axis;origin=float(P[2,3]);fixed=abs(origin-self.origin_z)<=1e-6 and abs(axis[2]-self.axis_z)<=1e-6;lower=cylinder_lower_z(origin,float(axis[2]),self.axial_min,self.axial_max,self.radius);gap=lower-table_z;vertices=np.asarray(self.remaining.vertices)@P[:3,:3].T+P[:3,3];bound=float(vertices[:,2].min()-table_z);remaining=bound if bound>=.003 else support_gap(vertices,self.remaining.faces,table_z)
        return dict(invariant_height_verified=bool(fixed),housing_lower_gap_m=float(gap),moving_surface_gap_m=float(remaining),nominal_housing_clear=bool(fixed and gap>0),uncertainty_scope='support observation uncertainty can exceed this static gap; not a force or absolute physical-clearance certificate')

_CACHE={}
def assess(geometry,poses,table_z):
    if geometry not in _CACHE:_CACHE[geometry]=UpperArmSupport(geometry)
    return _CACHE[geometry].evaluate(poses,table_z)
