"""Nominal motor preload and position-error coverage; no measured force claims."""
import sys,itertools
import numpy as np,trimesh
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_segment_v1';sys.path.insert(0,str(root));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'));from robot import Robot
    from mesh_contact import local_meshes,internal_intersections
    robot=Robot(URDF);g=Geometry();plan=read(root/'mesh_nominal_grasps.json')['plans'][0];C=np.array(plan['center_local_m']);radius=plan['radius_m'];R=np.array(plan['orientation']);card=read(SP/'cards/G033.json');run=LAB/'runs'/card['run_id'];layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');names=layout['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']));low=dict(zip(names,layout['lower']));high=dict(zip(names,layout['upper']));offsets=np.array(list(itertools.product([-.010,0.,.010],repeat=3)));centers=C+offsets;rows=[]
    for alpha in np.linspace(1.,1.4,9):
        hand={j:float(plan['open_hand'][j]+alpha*(value-plan['open_hand'][j])) for j,value in plan['closed_hand'].items()};legal=all(low[j]+.04<=v<=high[j]-.04 for j,v in hand.items());named=dict(base,**hand);meshes=local_meshes(g,robot,named);pairs=internal_intersections(g,meshes);table=min(float(np.min(((v-C)@R.T)[:,2])+radius) for _,v,_ in meshes);gap=[];normals=[]
        for k in [1,2]:
            name,v,f=next(x for x in meshes if x[0]==f'right_finger{k}_tip_link');mesh=trimesh.Trimesh(v,f,process=False);closest,distance,_=trimesh.proximity.closest_point_naive(mesh,centers);gap.append(distance-radius);normals.append((closest-centers)/np.maximum(distance[:,None],1e-9))
        gaps=np.array(gap).T;opposition=np.sum(normals[0]*normals[1],axis=1);reach=(gaps.max(1)<=0)&(opposition<-.7);nominal=13;row=dict(alpha=float(alpha),hand=hand,within_limit_reserve=legal,internal_intersections=pairs,table_clearance_m=table,offsets_m=offsets.tolist(),tip_surface_gaps_m=gaps.tolist(),opposition_cosines=opposition.tolist(),nominal_tip_gaps_m=gaps[nominal].tolist(),covered_grid_positions=int(reach.sum()),grid_positions=len(offsets),all_protections_nominal=bool(legal and not pairs and table>=.003),maximum_additional_joint_target_rad=max(abs(hand[j]-plan['closed_hand'][j]) for j in hand),scope='negative surface gap is intended motor-reference overlap, not physical penetration, realized contact force or grasp success');rows.append(row);print(round(alpha,2),'nominal gap mm',gaps[nominal]*1000,'coverage',int(reach.sum()),'table mm',round(table*1000,2),'self',len(pairs),flush=True)
    write(SP/'closure_margin_probe.json',dict(rows=rows,source_grasp_sha256=sha(root/'mesh_nominal_grasps.json'),simulation_calls=0,truth_used=False,selection_rule='compare bounded preload before altering a controller; retained grid coverage is geometric only, not a probability or certified error bound'))
if __name__=='__main__':main()
