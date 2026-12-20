import unittest
import numpy as np
from b2d.lab.golf27.segment_analysis import segment_telemetry


def records(stage='close',tick=2,protected=False):
    event=dict(skill_event='mesh27_control',tick=tick,stage=stage,status='executing',candidate_command=[.2,0.])
    row=dict(tick=tick,episode=1,names=['right_finger2_joint1','wrist'],q=[0.,0.],last_command=[0.,0.],issued=[0.,0.] if protected else [.2,0.],controller=dict(attempt=0,stage='second_'+stage))
    return [dict(skill_event='mesh27_domain',tick=tick-1,status='refined_route_available'),event],[row]


class Ownership(unittest.TestCase):
    def test_H008_inherited_protection_never_becomes_takeover(self):
        layers=[dict(tick=tick,issued=[.1],controller=dict(owner='independent_golf')) for tick in range(1195)]
        result=segment_telemetry([],layers,np.ones((3600,1)))
        self.assertEqual(result['changed_commands'],0)

    def test_view_and_owner_are_not_complete_grasp_route(self):
        events,layers=records('view')
        events[0]['status']='coarse_view_available'
        result=segment_telemetry(events,layers,np.ones((30,2)))
        self.assertEqual(result['arrivals'],0);self.assertEqual(result['changed_commands'],0)
        events.append(dict(skill_event='mesh27_domain',tick=2,status='refined_route_available'))
        result=segment_telemetry(events,layers)
        self.assertIsNone(result['arrivals'])
        self.assertEqual(result['refined_route_available'],1)
        events.append(dict(skill_event='mesh27_control',tick=3,stage='approach',phase_complete=True,measured_arm_arrived=True,current_measured_compliant=True))
        layers.append(dict(tick=3,controller=dict(owner='independent_golf',attempt=1)))
        self.assertEqual(segment_telemetry(events,layers)['arrivals'],1)

    def test_protection_blocks_claim_and_records_reasons(self):
        events,layers=records(protected=True)
        events.append(dict(skill_event='mesh27_domain',tick=1,status='finite_route_search_failed',route_report=dict(records=[dict(rejections=[dict(reason='table')],connections=[dict(reason='collision')],suffix_failure='withdraw_IK')],reason='finite_search')))
        result=segment_telemetry(events,layers,np.ones((30,2)))
        self.assertEqual(result['changed_commands'],0);self.assertEqual(result['protection_blocked_ticks'],[2])
        self.assertEqual(set(result['route_rejections']),{'finite_search','table','collision','withdraw_IK'})

    def test_response_requires_same_joint_three_steps_and_finite_window(self):
        events,layers=records();measured=np.zeros((80,2));measured[6:9,0]=.04
        result=segment_telemetry(events,layers,measured)
        self.assertEqual(result['motion_onset_step'],6);self.assertEqual(result['measured_closure_ticks'],[2])
        measured[:]=0;measured[40:,0]=.1
        self.assertIsNone(segment_telemetry(events,layers,measured)['motion_onset_step'])
        measured[:]=0;measured[6:9,1]=.5
        self.assertEqual(segment_telemetry(events,layers,measured)['measured_motion'],0)

    def test_new_intervention_direction_or_stage_ends_attribution(self):
        for change in ('stage','reverse','attempt'):
            events,layers=records();measured=np.zeros((30,2));measured[10:14,0]=.05
            if change=='stage':events.append(dict(skill_event='mesh27_control',tick=3,stage='trial_lift',status='aborted'))
            else:
                layers.append(dict(tick=3,q=[0,0],issued=[-.1,0] if change=='reverse' else [.2,0],last_command=[.2,0],controller=dict(attempt=1 if change=='attempt' else 0)))
            self.assertIsNone(segment_telemetry(events,layers,measured)['motion_onset_step'],change)

    def test_alternating_joint_responses_do_not_accumulate(self):
        events,layers=records();events[1]['candidate_command']=[.2,.2];layers[0]['issued']=[.2,.2]
        measured=np.zeros((30,2));measured[6,0]=.04;measured[7,1]=.04;measured[8,0]=.04
        self.assertEqual(segment_telemetry(events,layers,measured)['measured_motion'],0)

    def test_search_and_timeout_failures_are_not_physical_counterexamples(self):
        events,layers=records()
        for tick,reason in enumerate(('finite_search_exhausted','bounded_phase_progress_exhausted'),start=3):
            events.append(dict(skill_event='mesh27_control',tick=tick,stage='approach',status='aborted',reason=reason))
        result=segment_telemetry(events,layers,np.zeros((30,2)))
        self.assertEqual(result['physical_events'],[])
        self.assertEqual(len(result['execution_failures']),2)
        events.append(dict(skill_event='mesh27_control',tick=5,stage='transport',status='aborted',reason='load_lost',holding=dict(state='lost')))
        result=segment_telemetry(events,layers,np.zeros((30,2)))
        self.assertEqual(result['physical_events'][0]['physics_step'],14)
