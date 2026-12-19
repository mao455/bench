"""Measured waypoint ownership, bounded progress, and explicit holding handoff."""
import numpy as np
from tracking_guard import checked
from mesh_arm_route import clear,segment
from path_progress import advance

class LiftWitness:
    def __init__(self,origin):self.origin=np.asarray(origin,float);self.history=[]
    def update(self,tick,detection,palm):
        if detection is None or detection.get('tick')!=tick:self.history=[];return False,dict(reason='missing_current_sphere')
        C=np.asarray(detection['center'],float);P=np.asarray(palm,float);local=P[:3,:3].T@(C-P[:3,3])
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        self.history.append((tick,C.copy(),P[:3,3].copy(),local));self.history=self.history[-8:]
        if len(self.history)<3:return False,dict(reason='short_visual_motion_history',frames=len(self.history))
        first=self.history[0];spread=float(max(np.linalg.norm(x[3]-local) for x in self.history));rise=float(C[2]-self.origin[2]);motion=float(C[2]-first[1][2]);palm_motion=float(P[2,3]-first[2][2]);held=rise>=.025 and motion>=.015 and palm_motion>=.015 and spread<=.014
        return bool(held),dict(reason='current_visual_comotion' if held else 'visual_comotion_not_met',frames=len(self.history),rise_m=rise,object_window_motion_m=motion,palm_window_motion_m=palm_motion,local_spread_m=spread,scope='visual/kinematic witness, not force or strict scoring truth')

class Segment:
    def __init__(self,route,tick,grasp):
        self.route=route;self.grasp=grasp;self.started=tick;self.index=0;self.age=0;self.total_age=0;self.active=True;self.finished=False;self.failed=False;self.witness=LiftWitness(route['center']);self.held=False;self.last_visual=None;self.release_confirm=0
    def step(self,p,obs,detection=None,release_seen=False):
        tick=p.t-1;self.age+=1;self.total_age+=1;stage=self.route['waypoints'][self.index];name=stage['name'];nodes=stage.get('cartesian_nodes');node=getattr(self,'node_index',0) if getattr(self,'node_stage',None)==self.index else 0;self.node_stage=self.index;self.node_index=node;goal=np.array(nodes[node] if nodes else stage['q']);q=np.asarray(obs.q,float);last=np.asarray(p.last_target,float);names=p.layout.names;arms=[names.index(n) for g in ['right_arm','left_arm'] for n in p.layout.groups[g]];hand=[names.index(n) for n in p.layout.groups['right_hand']];limit=np.full(len(q),.08);limit[arms]=.04;tracking=np.full(len(q),.12);tracking[arms]=.08
        if getattr(self,'line_index',None)!=(self.index,node):
            self.line_index=(self.index,node);self.line_start=last.copy();self.line_fraction=0.
            path_ok,path_report=segment(p.routes.geometry,p.layout,self.line_start,goal,self.route['table_z_m'],np.array(self.route['box']))
            if not path_ok:
                self.active=False;self.failed=True
                return last.copy(),dict(stage=name,status='aborted',reason=dict(reason='actual_command_entry_path_rejected',path=path_report),changed=False,extra_ACT_calls=0)
        target,fraction,line_available=advance(self.line_start,goal,last,q,self.line_fraction,limit,tracking);self.line_fraction=fraction
        target=np.clip(target,p.layout.lower+1e-5,p.layout.upper-1e-5);valid,pairs,samples=checked(p.routes.geometry,names,q,target)
        boundary,why=clear(p.routes.geometry,p.layout,target,self.route['table_z_m'],np.array(self.route['box'])) if valid else (False,dict(reason='original_M_rejected',pairs=pairs))
        current_compliant=bool(np.all(q>=p.layout.lower-1e-4) and np.all(q<=p.layout.upper+1e-4))
        if not valid or not boundary or not current_compliant or self.total_age>self.route['estimated_policy_ticks']+70:
            self.active=False;self.failed=True
            return last.copy(),dict(stage=name,status='aborted',reason=why if not boundary else 'measured_limit_or_total_deadline',changed=False,extra_ACT_calls=0)
        P=p.robot.pose(dict(zip(names,q)));held,holding=self.witness.update(tick,detection,P)
        if detection is not None:self.last_visual=tick
        if name=='trial_lift' and held:self.held=True
        arm_arrived=float(np.max(abs(q[arms]-goal[arms])))<.025;hand_arrived=float(np.max(abs(q[hand]-goal[hand])))<.12;arrived=arm_arrived and hand_arrived
        if name=='close':arrived=arm_arrived and float(np.max(abs(last[hand]-goal[hand])))<.025 and self.age>=10
        if name=='trial_lift':arrived=arm_arrived and self.held
        if name in ['transport_raise','transport'] and self.last_visual is not None and tick-self.last_visual>10:target=last.copy();arrived=False
        if name=='withdraw':
            self.release_confirm=self.release_confirm+1 if release_seen else 0;arrived=arrived and self.release_confirm>=3
        if nodes and arrived and self.line_fraction>=1.-1e-9 and node<len(nodes)-1:
            self.node_index+=1;arrived=False
        if nodes and node<len(nodes)-1:arrived=False
        if arrived and self.age>=3:
            self.index+=1;self.age=0
            if self.index==len(self.route['waypoints']):self.active=False;self.finished=True
        if self.age>100:
            self.active=False;self.failed=True
        return target,dict(stage=name,status='finished' if self.finished else 'aborted' if self.failed else 'executing',holding=holding,held_witness=self.held,stage_age=self.age,total_age=self.total_age,original_M_samples=samples,current_measured_compliant=current_compliant,changed=bool(np.max(abs(target-last))>1e-7),extra_ACT_calls=0,phase_index=self.index,cartesian_node=node,cartesian_nodes=0 if nodes is None else len(nodes),path_fraction=self.line_fraction,path_progress_available=bool(line_available))
