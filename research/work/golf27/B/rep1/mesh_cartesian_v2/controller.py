"""Independent first-ball and golf control. No ACT import, query, or fallback."""
from pathlib import Path
import copy,json
import numpy as np
from first_ball import Policy as FirstBall
from calibration_memory import CalibrationMemory
from stereo_pair_silhouette import Observer as StereoObserver
from wrist_support import observe as wrist_entry
from held_sphere import observe as held_observe
from multi_view_gate import select
from chromatic_circles import edge_circles
from vision import world,F as OVERHEAD_F
from cartesian_route import plan,view_plan
from cartesian_skill import Segment
from tracking_guard import select as checked_reference


class Policy(FirstBall):
    def __init__(self,layout=None):
        folder=Path(__file__).parent
        self.grasps=json.loads((folder/'mesh_nominal_grasps.json').read_text())['plans']
        self.mesh_wrist_prior=json.loads((folder/'wrist_nominal_prior_v2.json').read_text())
        self.parameters={'grasp_index':0}
        super().__init__(layout)

    def configure(self,parameters):
        if set(parameters)-{'grasp_index'}:raise ValueError('Unsupported control parameter')
        index=parameters.get('grasp_index',0)
        if type(index) is not int or not 0<=index<len(self.grasps):raise ValueError('Invalid grasp index')
        self.parameters={'grasp_index':index}
        self.mesh_grasp=copy.deepcopy(self.grasps[index])

    def reset(self):
        super().reset()
        self.configure(self.parameters)
        self.mesh_memory=CalibrationMemory();self.mesh_stereo=StereoObserver()
        self.mesh=None;self.second_started=None;self.second_failed=False;self.second_finished=False
        self.first_retained_count=0;self.second_attempts=0;self.mesh_last_plan_tick=None
        self.search_center=None;self.search_tick=None;self.act_queries=0
        self.coarse_route=False;self.refinement_started=None;self.refinement_history=[]
        self.refinement_view_attempted=False
        self.view=None;self.view_attempted=False;self.view_done=False
        self.control_report={'owner':'independent_first_ball','ACT_calls':0}

    def entry_observation(self,obs,anchor=None):
        tick=self.t-1;cal=self.mesh_memory.calibration
        if anchor is None:
            proposals,report=self.mesh_stereo.coarse(obs,self.routes.geometry,self.layout.names,tick,cal)
            if self.view_done and cal is not None:
                candidates,wr=wrist_entry(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,None,cal['plane_corrected'][2]-.75,coarse=True)
                overhead=edge_circles(obs.rgb['cam_overhead'])
                matched_wrist=[]
                for candidate in candidates:
                    W=world(candidate['center']);depth=1.8-W[2]
                    if depth<=.2:continue
                    pixel=np.array([320+OVERHEAD_F*W[0]/depth,240-OVERHEAD_F*W[1]/depth])
                    matched=any(np.linalg.norm(np.array(o['pixel'][:2])-pixel)*depth/OVERHEAD_F<=.035 and abs(o['pixel'][2]*depth/OVERHEAD_F-.021)<.007 for o in overhead)
                    if matched:candidate['tick']=tick;matched_wrist.append(candidate)
                if proposals and matched_wrist:
                    proposals=[d for d in proposals if any(np.linalg.norm(np.asarray(d['center'])-w['center'])<=.04 for w in matched_wrist)]
                elif not proposals:proposals=matched_wrist
                report=dict(report,wrist=wr,agreed_candidates=len(proposals))
            return (proposals[0] if len(proposals)==1 else None),report
        stereo,sr=self.mesh_stereo.observe(obs,self.routes.geometry,self.layout.names,tick,cal,anchor)
        support=None if cal is None else cal['plane_corrected'][2]-.75
        wrist,wr=wrist_entry(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,anchor,support)
        detection,gate=select(stereo,wrist,tick,tick,tick)
        if detection:detection['tick']=tick
        return detection,dict(stereo=sr,wrist=wr,gate=gate,anchor_source='current_legal_RGB')

    def issue(self,obs,proposal,owner,reason=None):
        last=np.asarray(self.last_target,float);proposal=np.asarray(proposal,float)
        target,guard=checked_reference(self.layout,self.routes.geometry,np.asarray(obs.q),last,proposal)
        if target is None:
            self.second_failed=True;target=last.copy()
            reason='no_checked_motion_available_terminal_failure'
        self.control_report=dict(owner=owner,stage=self.mode,reason=reason,guard=guard,
            proposal=proposal.tolist(),issued=target.tolist(),ACT_calls=0,
            changed_indices=np.flatnonzero(abs(target-last)>1e-7).tolist(),
            guard_modified_indices=np.flatnonzero(abs(target-proposal)>1e-7).tolist())
        self.event('independent_control',**self.control_report)
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]

    def act(self,obs):
        source=self.support_source
        if self.second_started is not None and not self.second_failed and not self.second_finished and self.mesh_memory.calibration is None:
            source.choose(self,obs,None,[])
        self.mesh_memory.update(dict(observed=source.observed,calibration=source.calibration),self.t-1)
        if self.second_started is None:
            action=FirstBall.act(self,obs)
            hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand']]
            opened=np.max(abs(np.asarray(obs.q)[hand]-self.layout.initial_target[hand]))<.12
            fresh=self.last_visible is not None and self.t-self.last_visible<=10
            inside=fresh and self.C is not None and self.B is not None and np.linalg.norm(self.C[:2]-self.B[:2])<.16 and self.B[2]-.30<self.C[2]<self.B[2]+.06
            ready=self.mode=='retain' and opened and inside
            self.first_retained_count=self.first_retained_count+1 if ready else 0
            self.control_report=dict(owner='independent_first_ball',stage=self.mode,ACT_calls=0,issued=action[0].tolist())
            if self.first_retained_count>=3:
                self.second_started=self.t-1;self.mode='second_observe'
                self.event('independent_handoff',to='independent_golf',visual_first_retention=True,measured_open=True)
            return action
        if self.second_failed or self.second_finished:
            self.mode='second_failed' if self.second_failed else 'second_delivered'
            return self.issue(obs,self.last_target,'independent_terminal',reason='bounded_attempt_finished_no_ACT_fallback')
        if self.view is not None:
            self.mode='second_view_scan'
            if not self.view.active:
                self.second_failed=self.view.failed;self.view_done=self.view.finished;self.view=None
                return self.issue(obs,self.last_target,'independent_reobserve',reason='view_scan_completed')
            target,report=self.view.step(self,obs)
            self.event('independent_view_scan',**report,candidate_command=target.tolist())
            return self.issue(obs,target,'independent_view',reason=report['status'])
        if self.mesh is not None:
            if not self.mesh.active:
                self.second_failed=self.mesh.failed;self.second_finished=self.mesh.finished
                return self.issue(obs,self.last_target,'independent_terminal',reason='segment_complete_or_failed')
            if self.coarse_route and self.mesh.route['waypoints'][self.mesh.index]['name']=='approach':
                if self.refinement_started is None:self.refinement_started=self.t-1
                anchor=np.array(self.mesh.route['center'])
                calibration=self.mesh_memory.calibration
                table_z=anchor[2]-self.mesh_grasp['radius_m'] if calibration is None else float(calibration['plane_corrected'][2]-.75)
                found,report=held_observe(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,anchor,table_z,supported=True)
                candidate=None
                if len(found)==1:
                    candidate=np.array(found[0]['center'],float)
                self.refinement_history.append(candidate);self.refinement_history=self.refinement_history[-3:]
                ready=bool(len(self.refinement_history)==3 and all(x is not None for x in self.refinement_history) and max(np.linalg.norm((x-self.refinement_history[-1])[:2]) for x in self.refinement_history)<.008)
                self.event('independent_target_refinement',ready=ready,vision=report,current=found,refinement_center=None if candidate is None else candidate.tolist(),height_source='registered_static_support_memory' if self.mesh_memory.calibration is not None else 'current_raw_silhouette',coarse_center=anchor.tolist())
                if ready:
                    center=np.median(np.stack(self.refinement_history),axis=0)
                    route,report=plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),center,self.B,self.mesh_grasp,1190-(self.t-1))
                    self.event('mesh27_domain',status='refined_route_available' if route else 'refined_route_unavailable',route_report=report,selected_center=center.tolist(),selected_route=route)
                    if route is not None:self.mesh=Segment(route,self.t-1,self.mesh_grasp);self.coarse_route=False
                    else:self.second_failed=True
                elif self.t-1-self.refinement_started>=10 and not self.refinement_view_attempted:
                    self.refinement_view_attempted=True
                    route,report=view_plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),self.B,table_z,self.mesh_wrist_prior,1190-(self.t-1),center=anchor,lateral=True)
                    self.event('independent_refinement_view',accepted=route is not None,report=report,route=route)
                    if route is not None:
                        self.mesh=Segment(route,self.t-1,self.mesh_grasp);self.refinement_started=None;self.refinement_history=[]
                elif self.t-1-self.refinement_started>=30:self.second_failed=True
                return self.issue(obs,self.last_target,'independent_reobserve',reason='mandatory_current_wrist_refinement_before_descent')
            self.mode='second_'+self.mesh.route['waypoints'][self.mesh.index]['name']
            P=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))))
            anchor=P[:3,:3]@np.asarray(self.mesh_grasp['center_local_m'])+P[:3,3]
            found,vision=held_observe(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,anchor,anchor[2]-self.mesh_grasp['radius_m'])
            d=found[0] if len(found)==1 else None
            if d:d['tick']=self.t-1
            released=False
            if self.mode=='second_withdraw':
                release,_=self.entry_observation(obs,np.asarray(self.mesh.route['box']))
                released=release is not None and np.linalg.norm(np.asarray(release['center'])[:2]-np.asarray(self.mesh.route['box'])[:2])<.07
            target,report=self.mesh.step(self,obs,d,released)
            self.event('mesh27_control',**report,vision=vision,candidate_command=target.tolist(),observation_tick=self.t-1)
            return self.issue(obs,target,'independent_golf',reason=report['status'])
        if self.t-1-self.second_started>160 or self.second_attempts>=3:
            self.second_failed=True
            return self.issue(obs,self.last_target,'independent_terminal',reason='bounded_observation_or_route_search_exhausted')
        if self.mesh_last_plan_tick is not None and self.t-1-self.mesh_last_plan_tick<20:
            return self.issue(obs,self.last_target,'independent_reobserve',reason='bounded_reobservation_interval')
        detection,observation=self.entry_observation(obs)
        if detection is None:
            if not self.view_attempted and self.t-1-self.second_started>=10 and self.mesh_memory.calibration is not None:
                self.view_attempted=True
                route,report=view_plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),self.B,self.mesh_memory.calibration['plane_corrected'][2]-.75,self.mesh_wrist_prior,1190-(self.t-1))
                self.event('independent_view_plan',accepted=route is not None,report=report,route=route)
                if route is not None:self.view=Segment(route,self.t-1,self.mesh_grasp)
            self.event('mesh27_domain',status='unknown_observation',observation=observation)
            return self.issue(obs,self.last_target,'independent_reobserve',reason='current_visual_identity_unknown')
        self.mesh_last_plan_tick=self.t-1;self.second_attempts+=1
        if detection.get('coarse_only'):
            route,report=view_plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),self.B,self.mesh_memory.calibration['plane_corrected'][2]-.75,self.mesh_wrist_prior,1190-(self.t-1),center=detection['center'])
        else:
            route,report=plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),detection['center'],self.B,self.mesh_grasp,1190-(self.t-1))
        self.event('mesh27_domain',status='nominal_route_available' if route else 'finite_route_search_failed',route_report=report,selected_center=detection['center'],selected_observation_tick=self.t-1,selected_route=route,remaining_ticks=1190-(self.t-1))
        if route is None:return self.issue(obs,self.last_target,'independent_reobserve',reason='finite_IK_or_path_search_failed')
        self.coarse_route=bool(detection.get('coarse_only'));self.mesh=Segment(route,self.t-1,self.mesh_grasp)
        target,report=self.mesh.step(self,obs)
        self.event('mesh27_control',**report,candidate_command=target.tolist())
        return self.issue(obs,target,'independent_golf',reason='accepted_complete_route')
