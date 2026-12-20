import unittest
import numpy as np
from b2d.lab.golf27.segment_analysis import segment_telemetry
from b2d.lab.golf27.review import review_records, intersection
from b2d.lab.golf27.decisions import prefix, mechanism_key, qualification


class EvidenceChain(unittest.TestCase):
    def test_unknown_intersection_does_not_turn_into_failure(self):
        self.assertIsNone(intersection(None,True,True))
        self.assertIs(intersection(None,False,True),False)
        self.assertIs(intersection(True,True,True),True)

    def observed(self,mode):
        events=[];rows=[];measured=np.zeros((90,1))
        if mode!='unreached':
            events.append(dict(skill_event='mesh27_domain',tick=2,status='coarse_view_available' if mode=='view' else 'refined_route_available'))
            if mode not in ('view','blocked','unknown'):
                events.append(dict(skill_event='mesh27_control',tick=2,stage='approach',phase_complete=True,measured_arm_arrived=True,current_measured_compliant=True))
                rows.append(dict(tick=2,controller=dict(owner='independent_golf',attempt=0)))
            events.append(dict(skill_event='mesh27_control',tick=3,stage='view' if mode=='view' else 'close',status='executing',candidate_command=[.2]))
            rows.append(dict(tick=3,names=['right_finger2_joint1'],q=[0.],last_command=[0.],issued=[0.] if mode=='blocked' else [.2],controller=dict(attempt=0)))
            measured[9:12,0]=.05
        if mode=='late':measured[:]=0;measured[70:,0]=.1
        result=segment_telemetry(events,rows,measured)
        result['coverage_complete']=mode!='unknown'
        result['empty_lift']=True if mode=='empty' else None
        if mode in ('empty','slip'):
            result['physical_events'].append(dict(id=mode,kind='empty_lift' if mode=='empty' else 'load_lost',phase='trial_lift',physics_step=50,is_failure=True,earliest_decision='support'))
        return result

    def review(self,mode,batch='one',history=()):
        record=dict(status='truncated' if mode=='unknown' else 'complete',joint60='pass')
        return review_records([dict(id='synthetic')],[record],[self.observed(mode)],
            dict(id=batch,domain='fixed executed configuration',return_to='entry_or_support',discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['held'],alternative_values=['other'],alternative_method='other')),history)

    def test_unknown_recommendation_survives_final_output(self):
        result=self.review('unknown')
        self.assertEqual(result['next_experiment']['action'],'resolve_unknown_offline')
        self.assertTrue(result['next_experiment']['missing_evidence'])

    def test_two_observed_nonarrivals_return_to_entry(self):
        first=self.review('unreached')
        second=self.review('unreached','two',[first['entry']])
        self.assertEqual(second['next_experiment']['action'],'backtrack_entry')
        first=self.review('unknown')
        self.assertNotEqual(self.review('unknown','two',[first['entry']])['next_experiment']['action'],'backtrack_entry')

    def test_single_executed_empty_lift_refutes_only_its_domain(self):
        result=self.review('empty')
        self.assertEqual(result['next_experiment']['action'],'retract_mechanism')
        self.assertEqual(result['history_decision']['domain'],'fixed executed configuration')
        for mode in ('view','blocked','late'):
            self.assertNotEqual(self.review(mode)['next_experiment']['action'],'retract_mechanism')

    def test_two_executed_same_failures_backtrack_without_fake_handoff_false(self):
        first=self.review('slip')
        self.assertIsNone(first['entry']['handoff']['value'])
        second=self.review('slip','two',[first['entry']])
        self.assertEqual(second['next_experiment']['action'],'backtrack_mechanism')

    def test_failures_remain_per_run_not_one_cross_run_tick(self):
        first=self.observed('slip');second=self.observed('empty')
        second['physical_events'].append(dict(id='earlier',kind='joint_limit',phase='first_ball',physics_step=1,is_failure=True))
        result=review_records([dict(id='a'),dict(id='b')],[dict(status='complete'),dict(status='complete')],[first,second],dict(id='batch'))
        self.assertEqual([row['first_failure']['physics_step'] for row in result['per_run']],[50,1])
        self.assertEqual(len(result['entry']['failure_distribution']),2)

    def test_comparable_gain_reaches_independent_validation(self):
        legal=dict(tick=0,rgb_sha256={str(index):str(index) for index in range(5)},names=['joint'],q=[0.],issued=[0.],legal_controller_state_before_observe={})
        comparable=prefix([legal],[dict(legal)],0)['comparable']
        reference=dict(status='complete',confirmations=[10,None,None,None],first_ball_retained_through_second=True,physical_stages=[{},dict(never_lifted20mm=True),dict(entry=None)])
        candidate=dict(status='complete',confirmations=[10,20,40,None],first_ball_retained_through_second=True,physical_stages=[{},dict(measured_carry_lift_spans=[dict(start=11,end=20)]),dict(entry=30)])
        result=review_records([dict(id='a'),dict(id='b')],[reference,candidate],[self.observed('unreached'),self.observed('close')],dict(id='batch'),comparisons=[(0,1,comparable)])
        self.assertEqual(result['next_experiment']['action'],'validate_successor_gain')
        unmatched=review_records([dict(id='a'),dict(id='b')],[reference,candidate],[self.observed('unreached'),self.observed('close')],dict(id='batch'),comparisons=[(0,1,False)])
        self.assertNotEqual(unmatched['next_experiment']['action'],'validate_successor_gain')

    def test_numbers_do_not_reset_mechanism_and_training_is_not_validation(self):
        self.assertEqual(mechanism_key(dict(goal='support 1')),mechanism_key(dict(goal='support 2')))
        self.assertEqual(mechanism_key(dict(mechanism_key='support_v1',candidate='old_path')),mechanism_key(dict(mechanism_key='support_v2',candidate='new_path')))
        rows=[dict(layout=index,source_hash='frozen',frozen=True,split='validation',native=index<4,strict=index<4) for index in range(6)]
        self.assertTrue(qualification(rows));self.assertFalse(qualification(rows[:5]))
        self.assertFalse(qualification([dict(row,split='train') for row in rows]))
