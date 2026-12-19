import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab import core
from b2d.lab.golf27 import state,runner

class ExecutionAdmission(unittest.TestCase):
    def setUp(self):
        base=core.PROJECT/'runs/lab/tmp';base.mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=base,prefix='golf27_test_');self.lab=Path(self.tmp.name);self.sp=self.lab/'studies/golf27';self.sp.mkdir(parents=True)
        self.patches=[patch.object(core,'LAB',self.lab),patch.object(state,'LAB',self.lab),patch.object(state,'SP',self.sp),patch.object(runner,'LAB',self.lab),patch.object(runner,'SP',self.sp),patch.object(state,'verify_tools',return_value={'lock':'isolated_test'}),patch.object(runner,'verify_tools',return_value={'lock':'isolated_test'}),patch.object(state,'next_layout',return_value=[1927,1928])]
        for p in self.patches:p.start()
        state.prepare()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        # Immutable source snapshots need writable files for TemporaryDirectory cleanup.
        for p in self.lab.rglob('*'):
            if p.is_file():p.chmod(0o600)
        self.tmp.cleanup()
    def authorize(self,**kw):
        a=dict(study='golf27',simulation_authorized=True,authorization_id='TEST_ONLY',user_authorization='isolated unit fixture, not live authorization',max_runs=4,max_policy_steps=4760,max_wall_seconds=7200,per_run_seconds=1800,workers=1,split='paired',training=0);a.update(kw);core.write(self.sp/'authorization.json',a)
    def test_missing_authorization_cannot_reserve_or_clock(self):
        with self.assertRaises(PermissionError):state.register_batch()
        self.assertFalse((self.sp/'clock.json').exists());self.assertFalse((self.lab/'registry.sqlite').exists())
    def test_over_quota_cannot_reserve(self):
        self.authorize(max_runs=3)
        with self.assertRaises(PermissionError):state.register_batch()
        self.assertFalse((self.sp/'batches/G001.json').exists())
    def test_old_lock_is_rejected_before_execution(self):
        # Exercise real validator rather than the fixture patch.
        self.patches[5].stop()
        with self.assertRaises(core.LabError):state.verify_tools(core.PROJECT/'configs/research/handoff27/offline-v1.1.json')
        self.patches[5].start()
    def test_real_reserve_snapshot_and_launcher_boundary_without_process(self):
        self.authorize();batch=state.register_batch()
        self.assertEqual([c['arm'] for c in batch['cards']],['A','B','B','A'])
        self.assertEqual([c['episodes'][0] for c in batch['cards']],[1927,1927,1928,1928])
        self.assertFalse((self.sp/'clock.json').exists())
        with core.registry() as db:self.assertEqual(db.execute('select count(*) from samples').fetchone()[0],4)
        with patch.object(runner,'verify_official'),patch.object(runner,'heartbeat',return_value={'status':'ok'}),patch.object(runner,'Popen',side_effect=RuntimeError('TEST_EXECUTOR_BOUNDARY')) as launch,patch('b2d.lab.golf27.review.harvest',return_value={'test_only':'executor_reached'}):
            out=runner.execute('G001')
        self.assertEqual(out,{'test_only':'executor_reached'});launch.assert_called_once()
        self.assertIn('b2d.lab.golf27.service',launch.call_args.args[0]);self.assertTrue((self.sp/'clock.json').exists())
        clock=core.read(self.sp/'clock.json');self.assertEqual(state.start_clock()['clock_started_at'],clock['started_at'])
        with self.assertRaises(PermissionError):state.budget(1)
        self.assertEqual(len(state.register_batch()['cards']),4)
    def test_assignment_cannot_expand_past_authorized_four(self):
        self.authorize();p=self.sp/'proposed_G001.json';x=core.read(p);x['order']=['A','B','B','A','A'];x['layout_offsets']=[0,0,1,1,1];core.write(p,x)
        with self.assertRaises(core.LabError):state.register_batch()
        self.assertFalse((self.lab/'registry.sqlite').exists())
    def test_prediction_rules_cannot_change_after_prepare(self):
        self.authorize();p=self.sp/'proposed_G001.json';x=core.read(p);x['preregistration']['motion_rad']=0.;core.write(p,x)
        with self.assertRaises(core.LabError):state.register_batch()
        self.assertFalse((self.sp/'batches/G001.json').exists())
    def test_wrong_authorization_cannot_reuse_clock(self):
        self.authorize();state.start_clock();self.authorize(authorization_id='OLD_CLOCK_REPLACEMENT')
        with self.assertRaises(PermissionError):state.budget()
    def test_expired_clock_is_not_restarted(self):
        self.authorize();state.start_clock();p=self.sp/'clock.json';c=core.read(p);c['deadline']=1.;core.write(p,c)
        with self.assertRaises(PermissionError):state.start_clock()
        self.assertEqual(core.read(p)['deadline'],1.)

if __name__=='__main__':unittest.main()
