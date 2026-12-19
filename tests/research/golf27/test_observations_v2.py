import io,unittest
import numpy as np
from PIL import Image
from b2d.lab.golf27.observations_v2 import load_current,CAMS

class MissingRawPath:
    def __truediv__(self,value):return self
    def exists(self):return False

class ObservationClocks(unittest.TestCase):
    def recording(self):
        blobs=[]
        for color in [(240,0,0),(0,0,240)]:
            buffer=io.BytesIO();Image.new('RGB',(8,8),color).save(buffer,format='JPEG');blobs.append(np.frombuffer(buffer.getvalue(),np.uint8))
        return {'robot/qpos':np.array([[0.,0.],[.04,.02]]),**{f'cameras/{c}/rgb':blobs for c in CAMS}}
    def test_tick_and_picture_match_current_q(self):
        obs,meta=load_current(MissingRawPath(),1,1,self.recording(),[.04,.02]);self.assertEqual(meta['recorded_frame'],1);self.assertEqual(meta['truth_label_frame'],1);self.assertGreater(obs.rgb['cam_overhead'][0,0,2],200);np.testing.assert_allclose(obs.q,[.04,.02])
    def test_cross_tick_q_mismatch_rejected(self):
        with self.assertRaises(ValueError):load_current(MissingRawPath(),1,1,self.recording(),[0.,0.])

if __name__=='__main__':unittest.main()
