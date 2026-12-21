"""Measured waypoint ownership, bounded progress, and explicit holding handoff."""
import numpy as np
from tracking_guard import checked
from mesh_arm_route import clear,segment,drop_clear,APPROACH_ARM_STEP
from path_progress import advance

class LiftWitness:
    def __init__(self,origin):
        self.origin=np.asarray(origin,float)
        self.history=[]
        self.reference_local=None
        self.state='unknown'
        self.last_observed_tick=None

    def update(self,tick,detection,palm):
        if self.last_observed_tick is not None and tick-self.last_observed_tick>10:
            self.reference_local=None
        if detection is None or detection.get('tick')!=tick:
            self.history=[]
            self.state='unknown'
            return False,dict(reason='missing_current_sphere',state=self.state)
        center=np.asarray(detection['center'],float)
        pose=np.asarray(palm,float)
        if not np.isfinite(center).all() or not np.isfinite(pose).all():
            self.history=[]
            self.state='unknown'
            return False,dict(reason='invalid_current_geometry',state=self.state)
        local=pose[:3,:3].T@(center-pose[:3,3])
        self.last_observed_tick=tick
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        self.history.append((tick,center.copy(),pose[:3,3].copy(),local.copy()))
        self.history=self.history[-8:]
        rise=float(center[2]-self.origin[2])
        slip=None if self.reference_local is None else float(np.linalg.norm(local-self.reference_local))
        if self.reference_local is not None and (rise<.025 or slip>.014):
            self.reference_local=None
            self.state='lost'
            return False,dict(reason='observed_loss_of_load',state=self.state,rise_m=rise,relative_slip_m=slip)
        if len(self.history)<3:
            self.state='unknown'
            return False,dict(reason='short_visual_motion_history',state=self.state,frames=len(self.history))
        first=self.history[0]
        spread=float(max(np.linalg.norm(row[3]-local) for row in self.history))
        motion=float(center[2]-first[1][2])
        palm_motion=float(pose[2,3]-first[2][2])
        acquired=rise>=.025 and motion>=.015 and palm_motion>=.015 and spread<=.014
        held=rise>=.025 and spread<=.014 and (acquired or self.reference_local is not None)
        if held and self.reference_local is None:self.reference_local=local.copy()
        self.state='held' if held else 'not_held'
        return bool(held),dict(reason='current_visual_comotion' if held else 'visual_comotion_not_met',
            state=self.state,frames=len(self.history),rise_m=rise,object_window_motion_m=motion,
            palm_window_motion_m=palm_motion,local_spread_m=spread,relative_slip_m=slip,
            scope='current visual/kinematic witness, not force or strict scoring truth')

class Segment:
    def __init__(self,route,tick,grasp):
        self.route=route
        self.grasp=grasp
        self.started=tick
        self.index=0
        self.age=0
        self.total_age=0
        self.active=True
        self.finished=False
        self.failed=False
        self.witness=LiftWitness(route['center'])
        self.held=False
        self.last_visual=None
        self.release_confirm=0
        self.release_authorized=False
        self.failure_reason=None
        self.close_start=None
        self.close_response_count=0
        self.close_response_counts={}
        self.close_settled_count=0
        self.close_node_settled_count=0
        self.close_node_index=None
        self.approach_arm_previous=None
        self.approach_settled_count=0
        self.unknown_load_age=0
        self.validated_box=np.asarray(route['box'],float).copy()

    def check_box(self,p,measured,box):
        if box is None or np.shape(box)!=(3,) or not np.isfinite(box).all():
            return False,dict(reason='current_box_unknown')
        changed=not np.array_equal(box,self.validated_box)
        previous=measured
        for index in range(self.index,len(self.route['waypoints'])):
            stage=self.route['waypoints'][index]
            nodes=stage.get('cartesian_nodes',[stage['q']])
            start=getattr(self,'node_index',0) if index==self.index else 0
            if changed:
                for node in nodes[start:]:
                    target=np.asarray(node,float)
                    valid,report=segment(p.routes.geometry,p.layout,previous,target,self.route['table_z_m'],box)
                    if not valid:return False,dict(stage=stage['name'],path=report)
                    previous=target
            if stage['name']=='release' and (changed or index==self.index):
                if self.grasp.get('center_local_m') is None:
                    return False,dict(reason='release_geometry_unknown')
                target=np.asarray(stage['q'],float)
                pose=p.robot.pose(dict(zip(p.layout.names,measured if index==self.index else target)))
                center=pose[:3,:3]@np.asarray(self.grasp['center_local_m'])+pose[:3,3]
                if index==self.index and self.held and self.witness.history:
                    center=self.witness.history[-1][1]
                if np.linalg.norm(center[:2]-box[:2])>=.07 or center[2]<=box[2]+self.grasp['radius_m']:
                    return False,dict(reason='release_outside_current_box',center=center.tolist())
                valid,report=drop_clear(p.routes.geometry,p.layout,target,center,box,self.grasp['radius_m'])
                if not valid:return False,dict(reason='current_drop_path_rejected',path=report)
        self.validated_box=np.asarray(box).copy()
        return True,dict(revalidated=changed)

    def step(self,p,obs,detection=None,release_seen=False):
        tick=p.t-1
        self.age+=1
        self.total_age+=1
        stage=self.route['waypoints'][self.index]
        name=stage['name']
        nodes=stage.get('cartesian_nodes')
        node=getattr(self,'node_index',0) if getattr(self,'node_stage',None)==self.index else 0
        self.node_stage=self.index
        self.node_index=node
        goal=np.array(nodes[node] if nodes else stage['q'])
        measured=np.asarray(obs.q,float)
        last=np.asarray(p.last_target,float)
        names=p.layout.names
        pose=p.robot.pose(dict(zip(names,measured)))
        held,holding=self.witness.update(tick,detection,pose)
        self.held=held
        box=getattr(p,'B',None)
        valid,box_report=self.check_box(p,measured,box)
        if not valid:
            self.active=False;self.failed=True;self.failure_reason='box_route_invalidated'
            if name=='release':self.release_authorized=False
            return measured.copy(),dict(stage=name,status='aborted',reason=self.failure_reason,
                box=box_report,holding=holding,held_witness=self.held,changed=bool(np.max(abs(measured-last))>1e-7))
        arms=[names.index(joint) for group in ('right_arm','left_arm') for joint in p.layout.groups[group]]
        hand=[names.index(joint) for joint in p.layout.groups['right_hand']]
        limit=np.full(len(measured),.08)
        limit[arms]=.04
        if name=='approach' and any(stage['name']=='close' for stage in self.route['waypoints']):
            # Slow the final open-hand descent before contact. This remains
            # inside the original slew limit and all measured/path guards.
            limit[arms]=APPROACH_ARM_STEP
        if name=='transport':limit[arms]=self.route.get('transport_arm_step',.04)
        if name in ('transport_raise','transport') and 'loaded_phase_arm_step' in self.route:
            limit[arms]=self.route['loaded_phase_arm_step']
        tracking=np.full(len(measured),.12)
        tracking[arms]=.08
        if getattr(self,'line_index',None)!=(self.index,node):
            self.line_index=(self.index,node);self.line_start=last.copy();self.line_fraction=0.
            path_ok,path_report=segment(p.routes.geometry,p.layout,self.line_start,goal,self.route['table_z_m'],box)
            if not path_ok:
                self.active=False;self.failed=True;self.failure_reason='actual_command_entry_path_rejected'
                return last.copy(),dict(stage=name,status='aborted',reason=self.failure_reason,path=path_report,changed=False)
        previous_fraction=self.line_fraction
        target,fraction,line_available=advance(self.line_start,goal,last,measured,self.line_fraction,limit,tracking)
        self.line_fraction=fraction
        valid,pairs,samples=checked(p.routes.geometry,names,measured,target)
        boundary,why=clear(p.routes.geometry,p.layout,target,self.route['table_z_m'],box) if valid else (False,dict(reason='original_M_rejected',pairs=pairs))
        current_compliant=bool(np.isfinite(measured).all() and np.all(measured>=p.layout.lower-1e-4) and np.all(measured<=p.layout.upper+1e-4))
        if not valid or not boundary or not current_compliant or self.total_age>self.route['estimated_policy_ticks']+70:
            self.active=False;self.failed=True;self.failure_reason=why if not boundary else 'measured_limit_or_total_deadline'
            return last.copy(),dict(stage=name,status='aborted',reason=self.failure_reason,changed=False)
        measured_hand_error=float(np.max(abs(measured[hand]-goal[hand])))
        grasp_observation=dict(status='unknown',support='unknown',escape_resistance='unknown',force_measured=False,
            measured_hand_goal_error_rad=measured_hand_error,
            interpretation='following error can also reflect object obstruction; it is not a holding criterion')
        if detection is not None and detection.get('tick')==tick and self.grasp.get('center_local_m') is not None:
            predicted=pose[:3,:3]@np.asarray(self.grasp['center_local_m'])+pose[:3,3]
            observed=np.asarray(detection['center'],float)
            if np.isfinite(observed).all():
                grasp_observation.update(status='current_legal_visual_geometry',
                    template_center_m=predicted.tolist(),observed_center_m=observed.tolist(),
                    template_error_m=(observed-predicted).tolist(),
                    interpretation='template alignment and measured following only; actual finger-surface support remains unverified')
        if detection is not None and detection.get('tick')==tick:self.last_visual=tick
        self.unknown_load_age=self.unknown_load_age+1 if holding['state']=='unknown' else 0
        closure=dict(command_complete=False,response='not_triggered',force_measured=False,measured_complete=False,
            measured_hand_error_rad=measured_hand_error)
        if name=='close':
            if self.close_start is None:self.close_start=measured.copy()
            final_goal=np.asarray(stage['q'],float)
            final_node=not nodes or node==len(nodes)-1
            final_hand_error=float(np.max(abs(measured[hand]-final_goal[hand])))
            if self.close_node_index!=node:
                self.close_node_index=node;self.close_node_settled_count=0
            self.close_node_settled_count=self.close_node_settled_count+1 if measured_hand_error<.025 else 0
            fingers=self.grasp.get('fingers')
            groups={str(finger):[index for index in hand if names[index].startswith(f'right_finger{finger}_')] for finger in fingers} if fingers else {names[index]:[index] for index in hand}
            for finger,indices in groups.items():
                direction=np.sign(final_goal[indices]-self.close_start[indices])
                moved=bool(indices) and bool(np.any((measured[indices]-self.close_start[indices])*direction>.03))
                self.close_response_counts[finger]=self.close_response_counts.get(finger,0)+1 if moved else 0
            self.close_response_count=min(self.close_response_counts.values(),default=0)
            self.close_settled_count=self.close_settled_count+1 if final_node and final_hand_error<.025 else 0
            closure=dict(command_complete=bool(final_node and np.max(abs(target[hand]-final_goal[hand]))<.025),
                response='measured_closure' if self.close_response_count>=3 else 'blocked_or_following_unknown',
                response_ticks=self.close_response_count,finger_response_policy_ticks=dict(self.close_response_counts),
                force_measured=False,measured_complete=bool(self.close_settled_count>=3),
                measured_hand_error_rad=final_hand_error,settled_policy_ticks=self.close_settled_count)
            if nodes:closure.update(node_hand_error_rad=measured_hand_error,node_settled_policy_ticks=self.close_node_settled_count,final_node=final_node)
        measured_arm_error=float(np.max(abs(measured[arms]-goal[arms])))
        arm_arrived=measured_arm_error<.025
        hand_arrived=float(np.max(abs(measured[hand]-goal[hand])))<.12
        arrived=arm_arrived and hand_arrived
        precontact_settling=None
        if name=='approach' and any(stage['name']=='close' for stage in self.route['waypoints']):
            motion=None if self.approach_arm_previous is None else float(np.max(abs(measured[arms]-self.approach_arm_previous)))
            self.approach_arm_previous=measured[arms].copy()
            settled=measured_arm_error<.002 and motion is not None and motion<.001
            self.approach_settled_count=self.approach_settled_count+1 if settled else 0
            arrived=arrived and self.approach_settled_count>=3 and self.line_fraction>=1.-1e-9
            precontact_settling=dict(measured_arm_error_rad=measured_arm_error,
                measured_arm_motion_rad=motion,settled_policy_ticks=self.approach_settled_count,
                ready=self.approach_settled_count>=3,
                scope='hold the open hand until measured arm settling; original phase deadline and path guards unchanged')
        if name=='close':
            if nodes and not final_node:
                arrived=arm_arrived and self.close_node_settled_count>=3 and self.line_fraction>=1.-1e-9
            else:arrived=arm_arrived and closure['command_complete'] and closure['measured_complete'] and self.age>=10 and self.close_response_count>=3
        if name=='trial_lift':arrived=arm_arrived and self.held
        needs_load=name in ('transport_raise','transport') or (name=='release' and not self.release_authorized)
        if needs_load and not self.held:
            target=last.copy();arrived=False
            self.line_fraction=previous_fraction
            if holding['state'] in ('lost','not_held') or self.unknown_load_age>10:
                self.active=False;self.failed=True;self.failure_reason='load_lost' if holding['state']!='unknown' else 'load_observation_expired'
        elif name=='release':
            self.release_authorized=True
        if name=='withdraw':
            self.release_confirm=self.release_confirm+1 if release_seen else 0;arrived=arrived and self.release_confirm>=3
        if nodes and arrived and self.line_fraction>=1.-1e-9 and node<len(nodes)-1:
            self.node_index+=1;arrived=False
        if nodes and node<len(nodes)-1:arrived=False
        phase_complete=bool(arrived and self.age>=3 and not self.failed)
        if phase_complete:
            self.index+=1;self.age=0
            if self.index==len(self.route['waypoints']):self.active=False;self.finished=True
        if self.age>100:
            self.active=False;self.failed=True
            self.failure_reason='observed_empty_lift' if name=='trial_lift' and holding['state']=='not_held' else 'bounded_phase_progress_exhausted'
        return target,dict(stage=name,status='finished' if self.finished else 'aborted' if self.failed else 'executing',
            holding=holding,held_witness=self.held,closure=closure,precontact_settling=precontact_settling,grasp_observation=grasp_observation,reason=self.failure_reason,
            stage_age=self.age,total_age=self.total_age,original_M_samples=samples,
            current_measured_compliant=current_compliant,measured_arm_arrived=arm_arrived,
            measured_hand_arrived=hand_arrived,phase_complete=phase_complete,
            release_authorized=self.release_authorized,changed=bool(np.max(abs(target-last))>1e-7),
            phase_index=self.index,cartesian_node=node,cartesian_nodes=0 if nodes is None else len(nodes),
            path_fraction=self.line_fraction,path_progress_available=bool(line_available))
