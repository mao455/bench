"""Ledger recovery tests exercise billing and version boundaries without a simulator."""
import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LAB,write,read,lines,LabError
from b2d.lab.reach27 import state,runner,review
class RecoveryTests(unittest.TestCase):
    def setUp(self):
        (LAB/'tmp').mkdir(exist_ok=True);self.temp=tempfile.TemporaryDirectory(dir=LAB/'tmp');self.sp=Path(self.temp.name);write(self.sp/'authorization.json',dict(started_at='2026-12-17T15:33:53+00:00',deadline='2099-12-18T03:33:53+00:00'))
    def tearDown(self):self.temp.cleanup()
    def test_finished_resume_does_not_execute_or_bill(self):
        with patch.object(runner,'card',return_value={'id':'T'}),patch.object(runner,'lines',return_value=[dict(card_id='T',run_id='done')]),patch.object(runner.subprocess,'Popen') as pop:
            self.assertEqual(runner.execute('T'),dict(already_finished='done'));pop.assert_not_called()
    def test_new_retry_billed_old_card_not_billed_twice(self):
        c=dict(id='T1',node='n',parent_decision='p',freedom='different_path',H1='h1',H2='h2',prediction=dict(metric='Q1',op='==',value=1),on_refute='python test.py',change='c',category='retry',episodes=[1800],candidate=None,steps=400)
        with patch.object(state,'SP',self.sp),patch.object(state,'verify_tools'),patch.object(state,'reserve') as reserve,patch.object(state,'snapshot',return_value=self.sp/'snapshot'),patch.object(state,'register'),patch.object(state,'render'):
            state.preregister(c);self.assertEqual(state.budget()['nontrain_reserved'],1)
            with self.assertRaises(LabError):state.preregister(c)
            self.assertEqual(state.budget()['nontrain_reserved'],1)
            state.preregister(dict(c,id='T2'));self.assertEqual(state.budget()['nontrain_reserved'],2);self.assertEqual(reserve.call_count,2)
    def test_different_version_cannot_be_harvested(self):
        run=self.sp/'runs'/'rid';run.mkdir(parents=True);write(self.sp/'cards/T.json',dict(run_id='rid',candidate_hash='version-A'));write(run/'status.json',dict(state='executed'));write(run/'manifest.json',dict(card_id='T',candidate_hash='version-B'))
        with patch.object(review,'SP',self.sp),patch.object(review,'LAB',self.sp),patch.object(review,'live_pids',return_value=[]):
            with self.assertRaisesRegex(LabError,'Version/card mismatch'):review.harvest('T')
if __name__=='__main__':unittest.main()

class AdmissionTests(unittest.TestCase):
    def test_original_success_cannot_hide_engineering_failure(self):
        from b2d.lab.reach27.assessment import gate
        rows=[dict(Q1='pass',Q1_and_M=False) for _ in range(10)]
        self.assertEqual(gate(rows,8),dict(n=10,Q1=10,Q1_and_M=0,original=True,engineering=False))
    def test_unknowns_use_full_denominator(self):
        from b2d.lab.reach27.assessment import gate
        rows=[dict(Q1='pass',Q1_and_M=True) for _ in range(7)]+[dict(Q1='unknown',Q1_and_M=False) for _ in range(3)]
        self.assertFalse(gate(rows,8)['original']);self.assertEqual(gate(rows,8)['n'],10)
