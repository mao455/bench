"""Change only closed-hand motor references on an already selected safe route."""
from pathlib import Path
import json,copy,time
import numpy as np
from mesh_arm_route import plan as base_plan,segment
from joint_equivalents import minimum_ticks


def transform(route,measured,geometry,layout,hand,seconds):
    candidate=copy.deepcopy(route);start=time.monotonic();previous=np.asarray(measured,float);checks=[];original_previous=previous.copy();extra=0
    for original,stage in zip(route['waypoints'],candidate['waypoints']):
        if stage['name'] in ['close','trial_lift','transport_raise','transport']:
            for joint,value in hand.items():stage['q'][layout.names.index(joint)]=float(value)
        goal=np.array(stage['q']);ticks=minimum_ticks(previous,goal,layout)
        if ticks+8>100:return route,dict(accepted=False,reason='unchanged_phase_deadline_rejected',stage=stage['name'],minimum_ticks=ticks)
        if time.monotonic()-start>=seconds:return route,dict(accepted=False,reason='shared_search_budget_exhausted')
        good,report=segment(geometry,layout,previous,goal,route['table_z_m'],np.array(route['box']));checks.append(dict(stage=stage['name'],report=report))
        if not good:return route,dict(accepted=False,reason='original_path_checks_rejected',checks=checks)
        extra+=max(0,ticks-minimum_ticks(original_previous,np.array(original['q']),layout));previous=goal;original_previous=np.array(original['q'])
    candidate['estimated_policy_ticks']+=extra
    candidate['motor_reference_intervention']='checked_closed_hand_preload'
    candidate['preload_reference_route']=copy.deepcopy(route)
    return candidate,dict(accepted=True,reason='same_arm_route_checked_with_preload',checks=checks,additional_minimum_ticks=extra,scope='nominal motor reference and geometry only; no holding or force inference')


def plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=25):
    start=time.monotonic();route,report=base_plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds)
    if route is None:return None,report
    hand=json.loads(Path(__file__).with_name('preload_hand.json').read_text())['hand'];candidate,preload=transform(route,measured,geometry,layout,hand,max(0.,seconds-(time.monotonic()-start)))
    if candidate['estimated_policy_ticks']>remaining_ticks:return route,dict(report,preload=dict(accepted=False,reason='remaining_task_time'))
    return candidate,dict(report,preload=preload)
