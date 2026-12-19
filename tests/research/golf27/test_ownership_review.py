import unittest
from b2d.lab.golf27.ownership_review import segment_telemetry

class OwnershipReview(unittest.TestCase):
    def test_inherited_command_is_not_segment_takeover(self):
        e=[dict(skill_event='golf27_domain_command',tick=10,domain='available',parent_command=[0],candidate_command=[.1]),dict(skill_event='mesh27_domain',tick=10,status='finite_route_search_failed')]
        r=segment_telemetry(e,[dict(tick=10,issued=[.1])])
        self.assertEqual(r['changed_commands'],0);self.assertEqual(r['arrivals'],0)
    def test_outer_change_must_survive_final_layer(self):
        e=[dict(skill_event='mesh27_domain',tick=10,status='nominal_route_available'),dict(skill_event='mesh27_control',tick=10,status='executing',parent_command=[0],candidate_command=[.1])]
        self.assertEqual(segment_telemetry(e,[dict(tick=10,issued=[0])])['changed_commands'],0)
        self.assertEqual(segment_telemetry(e,[dict(tick=10,issued=[.1])])['changed_commands'],1)
    def test_missing_command_remains_unknown(self):
        r=segment_telemetry([dict(skill_event='mesh27_control',tick=10,status='executing')],[dict(tick=10,issued=[.1])])
        self.assertEqual(r['unverified_control_ticks'],[10]);self.assertEqual(r['changed_commands'],0)
