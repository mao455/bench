import unittest
import numpy as np
from b2d.control import JointLayout
from b2d.policies.custom import Policy
from b2d.remote import Session, serve_connection
from b2d.fetch import selections

spec = dict(active_joint_names=["ra", "lh", "la", "rh"],
            groups=dict(left_arm=["la"], right_arm=["ra"], left_hand=["lh"], right_hand=["rh"]),
            lower=[-2]*4, upper=[2]*4)


def req(v, command="get_action_chunk"):
    return dict(command=command, observation=dict(
        joint_action={"qpos": np.full(4, v)}, language="demo",
        observation={"cam_wrist_left":{"rgb":np.zeros((3, 4, 3), np.uint8)}},
        object_poses="exclude"))


class Tests(unittest.TestCase):
    def setUp(self):
        self.layout = JointLayout.from_dict(spec)
        self.s = Session(Policy(self.layout))
        self.s.dispatch(dict(command="reset",seed=18))

    def test_layout(self):
        targets = self.layout.unpack([1, 0, 0, -1])
        targets["left_arm"]["la"] = .25
        np.testing.assert_equal(self.layout.pack(targets), [1, 0, .25, -1])
        del targets["right_hand"]
        with self.assertRaises(ValueError):
            self.layout.pack(targets)

    def test_reset_and_update(self):
        a = self.s.dispatch(req(1))
        self.assertEqual(a.shape, (1, 4))
        self.assertEqual(a.dtype, np.float32)
        self.assertIsNone(self.s.dispatch(req(0, "update_after_action")))
        np.testing.assert_equal(self.s.dispatch(req(0)), a)
        self.s.dispatch(dict(command="reset",seed=19))
        np.testing.assert_equal(self.s.dispatch(req(-1)), -a)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            self.s.dispatch(req(float('nan')))
        self.s.policy.act = lambda obs: np.zeros((1, 3))
        with self.assertRaises(ValueError):
            self.s.dispatch(req(0))

    def test_invalid_targets(self):
        for v in (np.nan, 2.5):
            self.s.policy.act = lambda obs: np.full((1,4), v)
            with self.assertRaises(ValueError):
                self.s.dispatch(req(.2))

    def test_dispatch(self):
        class Mock:
            messages = iter([dict(command="reset"),req(.5),req(.3,"update_after_action"),dict(command="close")])
            result = []
            def recv_message(self,conn):
                return next(self.messages)
            def send_message(self,conn,item):
                self.result.append(item["result"])
        codec=Mock()
        serve_connection(None, codec, self.s)
        self.assertEqual(len(codec.result),4)
        np.testing.assert_equal(codec.result[1],np.full((1,4),.5))

    def test_probe(self):
        from b2d.policies.probe import Probe
        self.s = Session(Probe(self.layout, 'la'))
        self.s.dispatch(dict(command='reset'))
        q = np.vstack([self.s.dispatch(req(0)) for _ in range(28)])
        np.testing.assert_allclose(q[:, [0, 1, 3]], 0)
        np.testing.assert_allclose(q[-1], 0)
        self.assertAlmostEqual(q[14, 2], .01)

    def test_selection(self):
        plan=list(selections(["12","27","34"]))
        self.assertEqual(len(plan),7)
        self.assertTrue(all("old" not in f for _,f,_ in plan))
        self.assertEqual(sum("dp/checkpoints" in f for _,f,_ in plan),1)
        self.assertTrue(any("wuji_with_flange/act" in f for _,f,_ in plan))


if __name__ == "__main__":
    unittest.main()
