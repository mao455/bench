"""Exercise real selection/registration with isolated fixture ledger and no simulator."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.choice27 import state as s
from b2d.lab.core import write,append,read,LabError
class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.sp=self.root/'ledger';self.sp.mkdir();self.patch=patch.object(s,'SP',self.sp);self.patch.start()
        self.m=dict(goal='g',first_failure='f',decision='d',inputs=['q'],freedoms=['palm'],ownership='right',assumptions=['rigid'],trigger='t')
        self.spec=dict(id='anon',options=[dict(name='method',role='intervention',method=self.m)],chosen=['method'],evidence=[],without_new_evidence_next='X',outcomes_change_next={'new':'Y'},common_result='G',fork='pre-action',prediction={},order=['anonymous_run'],hard_stop='resources')
    def tearDown(self):self.patch.stop();self.tmp.cleanup()
    def test_real_select_refuses_renamed_suspended_behavior(self):
        key=s.family(self.m)
        for bid in ['swapped_second','swapped_first']:append(self.sp/'evidence.jsonl',dict(family=key,batch=bid,complete_batch=True,arrivals=0))
        with self.assertRaises(LabError):s.select(self.spec)
        changed=copy.deepcopy(self.spec);changed['options'][0]['name']='renamed';changed['chosen']=['renamed']
        with self.assertRaises(LabError):s.select(changed)
        changed['options'][0]['method']['freedoms']=['opposite approach side'];self.assertEqual(s.select(changed)['chosen'],['renamed'])
    def test_frozen_diagnostic_reference_keeps_anomaly(self):
        append(self.sp/'evidence.jsonl',dict(family=s.family(self.m),severe_unexplained_joint_anomaly=True,visual_command_changes=0))
        with self.assertRaises(LabError):s.select(self.spec)
        self.spec['options'][0]['role']='frozen_reference';r=s.select(self.spec);self.assertFalse(r['eligibility']['method']['eligible']);self.assertFalse(r['eligibility']['method']['visual_benefit_attributable'])
    def test_immutable_selection(self):
        s.select(self.spec)
        with self.assertRaises(LabError):s.select(self.spec)
    def test_register_missing_divergence_never_charges(self):
        s.select(self.spec);candidate=self.root/'method';candidate.mkdir();write(self.root/'divergence.json',dict(candidate_hash='hash',legal_inputs_only=True,actual_offline_command_divergence=False))
        request=dict(id='anonymous_run',selection='anon',option='method',role='intervention',candidate=str(candidate),episodes=[1818],divergence=str(self.root/'divergence.json'))
        with patch.object(s,'verify_tools'),patch.object(s,'candidate_hash',return_value='hash'),patch.object(s,'reserve') as reserve:
            with self.assertRaises(LabError):s.preregister(request)
            reserve.assert_not_called()
    def test_new_evidence_after_selection_blocks_registration(self):
        s.select(self.spec)
        for batch in ['x','y']:
            append(self.sp/'evidence.jsonl',dict(family=s.family(self.m),batch=batch,complete_batch=True,arrivals=0))
        request=dict(id='anonymous_run',selection='anon',option='method',role='intervention',candidate='unused',episodes=[1818])
        with patch.object(s,'verify_tools'),patch.object(s,'reserve') as reserve:
            with self.assertRaisesRegex(LabError,'Latest evidence suspended'):
                s.preregister(request)
            reserve.assert_not_called()

    def test_duplicate_card_never_charges(self):
        s.select(self.spec);append(self.sp/'experiments.jsonl',{'id':'anonymous_run'})
        with patch.object(s,'verify_tools'),patch.object(s,'reserve') as reserve:
            with self.assertRaises(LabError):s.preregister(dict(id='anonymous_run',selection='anon'))
            reserve.assert_not_called()
if __name__=='__main__':unittest.main()
