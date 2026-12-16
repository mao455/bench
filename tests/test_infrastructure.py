import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np
from b2d.control import JointLayout,Obs
from b2d.fetch import destination
from b2d.launch import parser,commands,PROJECT
from b2d.remote import Session
from b2d.policies.custom import Policy
from test_seed import spec,req

class InfrastructureTests(unittest.TestCase):
    def test_unknown_observation_fields_excluded(self):
        packet=req(0)['observation'];packet.update(seed=42,success=True,object_poses='private')
        obs=Obs.from_remote(packet)
        self.assertEqual(set(obs.__dict__),{'q','rgb','instruction'})

    def test_limits_finite_and_partition(self):
        for changes in ({'lower':[-float('inf')]*4},{'upper':[float('nan')]*4},{'active_joint_names':['x']*4}):
            with self.assertRaises(ValueError):JointLayout.from_dict(dict(spec,**changes))

    def test_no_path_escape(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):destination(Path(tmp),'assets','../../escape')

    def test_runtime_layout_checked_on_every_reset(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'layout.json';path.write_text(json.dumps(dict(spec,robot_key='robot',upstream_sha='sha')))
            session=Session(Policy(),path,'robot','sha')
            session.dispatch({'command':'reset'});self.assertEqual(session.dispatch(req(.1)).shape,(1,4))
            path.write_text(json.dumps(dict(spec,robot_key='wrong',upstream_sha='sha')))
            with self.assertRaises(ValueError):session.dispatch({'command':'reset'})

    @patch('b2d.launch.git_sha',return_value='testsha')
    @patch('b2d.launch.budget',return_value=(1149,'upstream test budget'))
    def test_launch_contract(self,*_):
        with TemporaryDirectory() as tmp:
            run=Path(tmp)
            for task,policy in [('12','act'),('12','dp'),('27','act'),('34','act'),('12','custom')]:
                args=parser().parse_args(['--task',task,'--policy',policy,'--episodes','5','--video'])
                plan=commands(args,run,12345)
                self.assertIn('1149',plan['simulator']);self.assertIn('--record-all',plan['simulator'])
                self.assertIn('127.0.0.1',plan['simulator'])
                self.assertEqual(plan['official_score_eligible'],policy!='custom')
            args=parser().parse_args(['--task','12','--policy','act','--episodes','0'])
            with self.assertRaises(ValueError):commands(args,run,1234)
            args=parser().parse_args(['--task','12','--policy','act','--channel','none'])
            with self.assertRaises(ValueError):commands(args,run,1234)
            args=parser().parse_args(['--task','12','--policy','act','--smoke-steps','10'])
            self.assertFalse(commands(args,run,1234)['official_score_eligible'])

    def test_actual_video_encode_decode(self):
        import io,h5py
        from PIL import Image
        from b2d.video import convert,CAMERAS
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/'synthetic.hdf5'
            with h5py.File(src,'w') as f:
                for camera in CAMERAS:
                    ds=f.create_dataset(f'cameras/{camera}/rgb',(3,),dtype=h5py.vlen_dtype(np.dtype('uint8')))
                    for n in range(3):
                        stream=io.BytesIO();Image.new('RGB',(64,32),(n*80,60,30)).save(stream,format='JPEG');ds[n]=np.frombuffer(stream.getvalue(),dtype='uint8')
            report=convert(src,Path(tmp)/'test.mp4')
            self.assertEqual(report['decoded_frames'],3);self.assertTrue(report['playable'])
            self.assertFalse(any(report['missing_frames'].values()))

class NativeResultTests(unittest.TestCase):
    def test_zero_exit_does_not_mask_fatal_or_episode_error(self):
        from b2d.launch import validate_native_result
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'metrics').mkdir()
            (root/'metrics/per_episode.jsonl').write_text('{"policy_query_count": 1}\n')
            for message in ('[run_policy] FATAL ERROR: missing assets','[ERROR] Episode 0 aborted'):
                (root/'simulator.log').write_text(message)
                with self.assertRaises(RuntimeError):validate_native_result(root,1)
            (root/'simulator.log').write_text('[done] Reached target')
            self.assertEqual(validate_native_result(root,1),1)
            with self.assertRaises(RuntimeError):validate_native_result(root,2)
            (root/'metrics/per_episode.jsonl').write_text('{"policy_query_count": 0}\n')
            with self.assertRaises(RuntimeError):validate_native_result(root,1)

class HoldCommandTests(unittest.TestCase):
    def test_hold_preserves_prior_valid_command_without_clipping_measurement(self):
        layout=JointLayout.from_dict(dict(spec,lower=[0]*4,initial_hold_target=[.1]*4))
        session=Session(Policy(layout));session.dispatch({'command':'reset'})
        action=session.dispatch(req(-.00001))
        np.testing.assert_allclose(action,[[.1]*4])
        np.testing.assert_allclose(session.policy.initial_q,[-.00001]*4)
        session.policy.act=lambda obs: np.full((1,4),-.00001)
        with self.assertRaises(ValueError):session.dispatch(req(-.00001))
        with self.assertRaises(ValueError):JointLayout.from_dict(dict(spec,initial_hold_target=[3]*4))
