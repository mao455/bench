import unittest
from b2d.lab.reach27.fork_evidence import intervention_ticks
class ForkEvidenceTests(unittest.TestCase):
 def test_recency_uses_change_not_first_ball_handoff(self):
  a=[dict(skill_event='prepare_ACT_handoff',tick=310),dict(skill_event='ACT_forecast_age_rule_changed',tick=400)];r=intervention_ticks('full_ACT_recency_pair',a,[]);self.assertEqual((r['tick_a'],r['tick_b']),(400,400))
 def test_reference_waits_for_changed_command(self):
  a=[dict(skill_event='ACT_measured_reference_choice',tick=400,proposal_changed=False),dict(skill_event='ACT_measured_reference_choice',tick=455,proposal_changed=True)];r=intervention_ticks('full_measured_reference_pair',a,[]);self.assertEqual(r['tick_a'],455)
 def test_unreached_capture_does_not_claim_prefix_match(self):
  r=intervention_ticks('full_capture_motion_pair',[dict(skill_event='prepare_ACT_handoff',tick=300)],[]);self.assertFalse(r['reached']);self.assertIsNone(r['tick_a'])
 def test_capture_requires_real_handover_from_three_disagreeing_frames(self):
  e=[dict(skill_event='tennis_capture_motion_witness',tick=t,eligible=True,fixed_prior_gate=False) for t in [100,101,102]];self.assertFalse(intervention_ticks('full_capture_motion_pair',e,[])['reached']);e.append(dict(skill_event='tennis_trial_lift_observed',tick=102));self.assertEqual(intervention_ticks('full_capture_motion_pair',e,[])['tick_a'],102)
 def test_existing_original_categories_are_left_to_original_fork(self):self.assertIsNone(intervention_ticks('AA_repeat',[],[]))

 def test_sphere_route_requires_found_full_path(self):
  events=[dict(skill_event="sphere_route_prospective",tick=1100,found=False),dict(skill_event="sphere_route_prospective",tick=1102,found=True)];r=intervention_ticks("full_sphere_route_pair",events,[]);self.assertEqual(r["tick_a"],1102)

 def test_golf_observation_alone_is_not_intervention(self):
  events=[dict(skill_event='golf_lateral_prospective',tick=420,command_changed=False),dict(skill_event='golf_lateral_prospective',tick=425,command_changed=True)]
  self.assertEqual(intervention_ticks('full_golf_lateral_pair',events,[])['tick_a'],425)
  self.assertFalse(intervention_ticks('full_golf_lateral_pair',events[:1],[])['reached'])

 def test_partner_waits_until_parent_would_take_control(self):
  ev=[dict(skill_event='partner_activity_prospective',tick=625,parent_would_handoff=False,deferred=True),dict(skill_event='partner_activity_prospective',tick=627,parent_would_handoff=True,deferred=True)]
  self.assertEqual(intervention_ticks('full_partner_activity_pair',ev,[])['tick_a'],627)

 def test_finger_feedback_requires_sent_change(self):
  ev=[dict(skill_event='finger_feedback_prospective',tick=436,active=True,command_changed=False),dict(skill_event='finger_feedback_prospective',tick=438,active=True,command_changed=True)]
  self.assertEqual(intervention_ticks('full_finger_feedback_pair',ev,[])['tick_a'],438)

 def test_bilateral_new_fork_is_left_or_partner_not_inherited_right_guard(self):
  ev=[dict(skill_event='bilateral_feedback_prospective',tick=440,side='right',command_changed=True),dict(skill_event='bilateral_feedback_prospective',tick=600,side='left',command_changed=True)]
  self.assertEqual(intervention_ticks('full_bilateral_feedback_pair',ev,[])['tick_a'],600)

 def test_contact_order_requires_actual_command_change(self):
  ev=[dict(skill_event='golf_thumb_sequence_prospective',tick=410,command_changed=False),dict(skill_event='golf_thumb_sequence_prospective',tick=413,command_changed=True)]
  self.assertEqual(intervention_ticks('full_contact_order_pair',ev,[])['tick_a'],413)
  self.assertFalse(intervention_ticks('full_contact_order_pair',ev[:1],[])['reached'])

 def test_split_ownership_requires_actual_left_change(self):
  ev=[dict(skill_event='split_control_command',tick=890,command_changed=False),dict(skill_event='split_control_command',tick=891,command_changed=True)]
  self.assertEqual(intervention_ticks('full_split_ownership_pair',ev,[])['tick_a'],891)

 def test_held_reference_selection_without_a_sent_change_is_not_fork(self):
  ev=[dict(skill_event='held_reference_choice_changed',tick=840),dict(skill_event='held_reference_new_command',tick=841,command_changed=True)]
  self.assertEqual(intervention_ticks('full_held_reference_pair',ev,[])['tick_a'],841)
  self.assertFalse(intervention_ticks('full_held_reference_pair',ev[:1],[])['reached'])
