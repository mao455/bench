import json
import tempfile
import unittest
from pathlib import Path
import h5py
import numpy as np
from b2d.lab.choice27.joints import audit

class MissingWindowTests(unittest.TestCase):
    def recording(self, qvalue, complete):
        with tempfile.TemporaryDirectory() as directory:
            run=Path(directory);(run/'audit').mkdir();(run/'recordings').mkdir()
            name='right_finger1_joint1';urdf=run/'model.urdf'
            urdf.write_text(f'<robot><joint name="{name}" type="revolute"><limit lower="0" upper="1"/></joint></robot>')
            layout=dict(active_joint_names=[name],full_joint_names=[name],active_indices=[0],mimic_rules=[],units={name:'rad'},lower=[0],upper=[1],urdf=str(urdf))
            (run/'audit/layout_episode_000001.json').write_text(json.dumps(layout))
            with h5py.File(run/'recordings/episode_000001.hdf5','w') as f:
                f['robot/qpos']=np.full((20,1),qvalue)
                f['action/commanded']=np.full((20,1),.5)
                f['meta/frame_count']=20
            return audit(run,1,native_complete=complete)

    def test_seen_failure_survives_missing_prefix_tail(self):
        r=self.recording(-.02,False)
        self.assertEqual(r['J400']['status'],'fail')
        self.assertEqual(r['Jfull']['status'],'fail')

    def test_unseen_prefix_tail_cannot_pass(self):
        r=self.recording(.5,True)
        self.assertEqual(r['J400']['status'],'unknown')
        self.assertEqual(r['Jfull']['status'],'pass')

    def test_truncated_clean_full_window_is_unknown(self):
        self.assertEqual(self.recording(.5,False)['Jfull']['status'],'unknown')

if __name__=='__main__':unittest.main()
